"""
rule_engine.py
A rule layer that sits on top of your ML model for food freshness and shelf life.

The rule layer never replaces the model. It adds checks:
  1. Hard rotten rules  : one fired rule makes the item Rotten (days left = 0).
  2. Soft rotten rules  : two fired rules make the item Rotten.
  3. Warning rules      : each fired rule cuts the days left.
  4. Protect step       : stops a weak "Rotten" call from the model when no rotten rule fired.
  5. Flags              : notes for the user (unsafe potato, high gas, adulteration suspicion).

All limits (thresholds) are learned from YOUR Fresh images by the calibrate step.
No limit is typed in by hand. The few SETTINGS below are design choices to tune on a
validation set.

Commands
  python rule_engine.py validate
  python rule_engine.py features DATASET_ROOT features.csv
  python rule_engine.py calibrate features.csv thresholds.json
  python rule_engine.py demo
DATASET_ROOT must look like:  DATASET_ROOT/<food>/<label>/<image files>
  food  = apple, banana, bell_pepper ... (same names as in food_rules.json)
  label = Fresh, Rotten, Adulterated
"""
import glob
import json
import os
import sys

import cv2
import numpy as np

RULES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "food_rules.json")

# Starting values. Tune them on your validation set. They are settings, not results.
SETTINGS = {
    "work_size": 256,        # longest image side after resize
    "dark_delta": 40,        # how far below the food's own median lightness counts as dark
    "open_frac": 0.04,       # patch cleaning size as a fraction of food size
    "warn_pct": 90,          # warn limit = this percentile of Fresh images
    "rot_pct": 99,           # rotten limit = this percentile of Fresh images
    "min_fresh_images": 30,  # fewest Fresh images needed to set limits for a food
    "protect_conf": 0.6,     # model confidence below this lets the protect step act
    "warn_penalty": 0.85,    # days multiplier per fired warning rule
    "max_warnings": 3,       # most warning rules counted
    "soft_needed": 2,        # soft rotten rules needed to decide Rotten
    "min_food_frac": 0.05,   # food must cover at least this share of the image
    "adulter_z": 3.0,        # z score limit for the adulteration suspicion flag
}
ROTTEN_LABEL = "Rotten"

# Standard colour bins in OpenCV HSV (H 0 to 179, S and V 0 to 255).
COLOUR_BINS = {
    "green":  lambda H, S, V: (H >= 35) & (H <= 85) & (S >= 50) & (V >= 50),
    "yellow": lambda H, S, V: (H >= 20) & (H < 35) & (S >= 60) & (V >= 100),
    "orange": lambda H, S, V: (H >= 8) & (H < 20) & (S >= 100) & (V >= 140),
    "red":    lambda H, S, V: ((H < 8) | (H >= 170)) & (S >= 100) & (V >= 70),
    "brown":  lambda H, S, V: (H >= 5) & (H < 25) & (S >= 60) & (V < 140) & (V >= 50),
    "black":  lambda H, S, V: V < 50,
    "white":  lambda H, S, V: (S < 40) & (V >= 170),
}

IMAGE_FEATURES = (
    [f"{c}_share" for c in COLOUR_BINS]
    + ["dark_share", "spot_density", "largest_patch", "mould_white", "mould_green",
       "wrinkle", "shape_irregularity", "sat_mean", "sat_std", "gloss",
       "sprout_score", "black_mole_count"]
)
# For these, one bad object in a picture must count, so we take the worst object.
WORST_FEATURES = {"largest_patch", "mould_white", "mould_green", "black_share", "shape_irregularity", "sprout_score", "black_mole_count"}


# ----------------------------------------------------------------------------
# Rules loading and checking
# ----------------------------------------------------------------------------
def load_rules(path=RULES_FILE):
    with open(path) as fh:
        data = json.load(fh)
    foods = data["foods"]
    for name, cfg in list(foods.items()):
        if "extends" in cfg:
            base = dict(foods[cfg["extends"]])
            base.update({k: v for k, v in cfg.items() if k != "extends"})
            foods[name] = base
    return data


def conditions_of(rule):
    return [c["f"] for c in rule["all"]]


def validate_rules(data):
    """Checks that no hard rotten rule depends only on a normal sign, and no rule uses a switched off feature."""
    problems = []
    for food, cfg in data["foods"].items():
        off = set(cfg.get("features_off", []))
        safe = set(cfg.get("never_rot_alone", []))
        for r in cfg["rules"]:
            feats = conditions_of(r)
            if set(feats) & off:
                problems.append(f"{food}/{r['id']}: uses a switched off feature {set(feats) & off}")
            if r["type"] == "hard_rotten" and set(feats) <= safe:
                problems.append(f"{food}/{r['id']}: hard rotten rule uses only normal sign features {feats}")
    return problems


# ----------------------------------------------------------------------------
# Image features
# ----------------------------------------------------------------------------
def segment_food(img):
    """Food mask with GrabCut. Replace with your own segmentation if you have a better one."""
    h, w = img.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    rect = (int(0.05 * w), int(0.05 * h), int(0.9 * w), int(0.9 * h))
    bgd = np.zeros((1, 65))
    fgd = np.zeros((1, 65))
    cv2.grabCut(img, mask, rect, bgd, fgd, 3, cv2.GC_INIT_WITH_RECT)
    fg = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return fg.astype(bool)


def _largest_component_stats(binary):
    n, labels, stats, _ = cv2.connectedComponentsWithStats(binary.astype(np.uint8), connectivity=8)
    if n <= 1:
        return 0, 0
    areas = stats[1:, cv2.CC_STAT_AREA]
    return int(areas.max()), int(len(areas))


def _features_one(img, mask, hsv, lab, gray, local_std):
    area = int(mask.sum())
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    f = {}
    for name, fn in COLOUR_BINS.items():
        f[f"{name}_share"] = float((fn(H, S, V) & mask).sum() / area)

    L = lab[..., 0].astype(np.float32)
    med = float(np.median(L[mask]))
    dark = (L < med - SETTINGS["dark_delta"]) & mask
    f["dark_share"] = float(dark.sum() / area)

    # Many small spots (freckles) versus one big patch (rot).
    _, n_spots = _largest_component_stats(dark)
    f["spot_density"] = float(n_spots / area * 1000.0)
    k = max(3, int(SETTINGS["open_frac"] * np.sqrt(area)))
    opened = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    big, _ = _largest_component_stats(opened)
    f["largest_patch"] = float(big / area)

    # Fuzzy growth: right colour AND rough texture (smooth bloom or smooth peel is ignored).
    textured = local_std > np.median(local_std[mask])
    white_c = (S < 60) & (V >= 140)
    green_c = (H >= 35) & (H <= 110) & (S >= 30) & (S <= 140)
    k3 = np.ones((3, 3), np.uint8)
    for name, cand in (("mould_white", white_c), ("mould_green", green_c)):
        m = (cand & textured & mask).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k3)
        f[name] = float(m.sum() / area)

    lap = cv2.Laplacian(cv2.GaussianBlur(gray, (3, 3), 0), cv2.CV_32F)
    f["wrinkle"] = float(np.abs(lap)[mask].mean())

    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    sprout_score = 0.0
    if cnts:
        cnt = max(cnts, key=cv2.contourArea)
        hull_area = cv2.contourArea(cv2.convexHull(cnt))
        solidity = cv2.contourArea(cnt) / hull_area if hull_area > 0 else 1.0
        f["shape_irregularity"] = float(max(0.0, 1.0 - solidity))

        # Sprout protrusion detection via contour convexity defects
        hull_idx = cv2.convexHull(cnt, returnPoints=False)
        if hull_idx is not None and len(hull_idx) > 3 and len(cnt) > 3:
            try:
                defects = cv2.convexityDefects(cnt, hull_idx)
                if defects is not None:
                    area_c = cv2.contourArea(cnt)
                    min_depth = max(3.5, np.sqrt(area_c) * 0.025)
                    for d_idx in range(defects.shape[0]):
                        d_val = defects[d_idx, 3] if defects.ndim == 2 else defects[d_idx, 0, 3]
                        if d_val / 256.0 > min_depth:
                            sprout_score += 1.0
            except Exception:
                pass
    else:
        f["shape_irregularity"] = 0.0
    f["sprout_score"] = float(sprout_score)

    # Discrete surface dark moles / sclerotia (e.g. Rhizoctonia on potato)
    num_cc, _, stats_cc, _ = cv2.connectedComponentsWithStats(dark.astype(np.uint8), connectivity=8)
    mole_cnt = 0
    if num_cc > 1:
        for i in range(1, num_cc):
            cc_area = stats_cc[i, cv2.CC_STAT_AREA]
            if 8 <= cc_area <= int(area * 0.15):
                mole_cnt += 1
    f["black_mole_count"] = float(mole_cnt)

    # Adulteration suspicion features (used for a flag only).
    f["sat_mean"] = float(S[mask].mean())
    f["sat_std"] = float(S[mask].std())
    f["gloss"] = float(((V >= 240) & (S < 30) & mask).sum() / area)
    return f


def extract_features(img_bgr, per_object=False, mask=None):
    """Returns a feature dict, or None when the food cannot be found."""
    h, w = img_bgr.shape[:2]
    scale = SETTINGS["work_size"] / max(h, w)
    img = cv2.resize(img_bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    if mask is None:
        mask = segment_food(img)
    elif mask.shape != img.shape[:2]:
        mask = cv2.resize(mask.astype(np.uint8), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
    if mask.sum() < SETTINGS["min_food_frac"] * mask.size:
        return None

    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    mean = cv2.blur(gray, (7, 7))
    local_std = np.sqrt(np.maximum(cv2.blur(gray * gray, (7, 7)) - mean * mean, 0))

    if not per_object:
        return _features_one(img, mask, hsv, lab, gray, local_std)

    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    total = mask.sum()
    objs = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 0.01 * total and stats[i, cv2.CC_STAT_AREA] >= 200]
    if len(objs) <= 1:
        return _features_one(img, mask, hsv, lab, gray, local_std)
    results, weights = [], []
    for i in objs:
        results.append(_features_one(img, labels == i, hsv, lab, gray, local_std))
        weights.append(stats[i, cv2.CC_STAT_AREA])
    out = {}
    for key in results[0]:
        vals = np.array([r[key] for r in results])
        out[key] = float(vals.max()) if key in WORST_FEATURES else float(np.average(vals, weights=weights))
    return out


# ----------------------------------------------------------------------------
# Decision logic
# ----------------------------------------------------------------------------
def _cond_true(cond, feats, food_thr):
    f = cond["f"]
    if f not in feats or feats[f] is None:
        return False
    limit = food_thr.get(f, {}).get(cond["t"])
    if limit is None:
        return False
    if cond.get("op", ">") == ">":
        return feats[f] > limit
    return feats[f] <= limit


def _fired(rules, feats, food_thr):
    return [r for r in rules if all(_cond_true(c, feats, food_thr) for c in r["all"])]


def adulteration_flag(feats, food_thr):
    """Flag only. Real adulteration needs the ML model to decide."""
    stats = food_thr.get("_fresh_stats", {})
    z_hits = []
    for f in ("sat_mean", "sat_std", "gloss"):
        s = stats.get(f)
        if s and s["std"] > 0 and f in feats:
            z = abs(feats[f] - s["mean"]) / s["std"]
            if z > SETTINGS["adulter_z"]:
                z_hits.append(f)
    return z_hits


def apply_rules(food, feats, model_out, data, thresholds, sensors=None):
    """
    food      : key in food_rules.json, for example "banana"
    feats     : dict from extract_features
    model_out : {"label": "Fresh", "probs": {"Fresh": 0.7, "Rotten": 0.2, ...}, "days": 5.0}
    thresholds: dict loaded from thresholds.json
    sensors   : optional dict, for example {"gas": 123.0}. Same names as the calibrated columns.
    """
    cfg = data["foods"][food]
    food_thr = thresholds.get(food)
    if food_thr is None:
        raise ValueError(f"No thresholds for {food}. Run the calibrate step first.")
    feats = dict(feats)
    if sensors:
        feats.update(sensors)

    rules = cfg["rules"] + data.get("global_rules", [])
    fired = _fired(rules, feats, food_thr)
    hard = [r for r in fired if r["type"] == "hard_rotten"]
    soft = [r for r in fired if r["type"] == "soft_rotten"]
    warns = [r for r in fired if r["type"] == "warning"]
    flags = [r["why"] for r in fired if r["type"] == "flag"]

    label = model_out["label"]
    days = float(model_out["days"])
    probs = model_out.get("probs", {})
    reasons = []

    if hard:
        label, days = ROTTEN_LABEL, 0.0
        reasons += [f"HARD: {r['why']}" for r in hard]
    elif len(soft) >= SETTINGS["soft_needed"]:
        label, days = ROTTEN_LABEL, 0.0
        reasons += [f"SOFT: {r['why']}" for r in soft]
    elif label == ROTTEN_LABEL and not soft and probs.get(ROTTEN_LABEL, 1.0) < SETTINGS["protect_conf"]:
        others = {k: v for k, v in probs.items() if k != ROTTEN_LABEL}
        if others:
            label = max(others, key=others.get)
            reasons.append("PROTECT: model was unsure about Rotten and no rotten rule fired.")
            days = max(days, 0.0)
    if label == ROTTEN_LABEL:
        days = 0.0
    else:
        n = min(len(warns), SETTINGS["max_warnings"])
        if n:
            days *= SETTINGS["warn_penalty"] ** n
            reasons += [f"WARN: {r['why']}" for r in warns[:n]]

    hits = adulteration_flag(feats, food_thr)
    if hits:
        flags.append("Colour or shine is unusual for this food (" + ", ".join(hits) + "). Check for adulteration.")

    return {"label": label, "days": round(days, 2), "reasons": reasons, "flags": flags,
            "fired": [r["id"] for r in fired]}


# ----------------------------------------------------------------------------
# Feature table and calibration
# ----------------------------------------------------------------------------
def build_feature_table(root, out_csv, data):
    import pandas as pd
    rows = []
    for food_dir in sorted(glob.glob(os.path.join(root, "*"))):
        food = os.path.basename(food_dir).lower().replace(" ", "_")
        if food not in data["foods"]:
            print("skip folder (not in rules):", food)
            continue
        per_obj = data["foods"][food].get("per_object", False)
        for label_dir in sorted(glob.glob(os.path.join(food_dir, "*"))):
            label = os.path.basename(label_dir)
            for p in glob.glob(os.path.join(label_dir, "*")):
                img = cv2.imread(p)
                if img is None:
                    continue
                f = extract_features(img, per_object=per_obj)
                if f is None:
                    continue
                f.update({"food": food, "label": label, "file": p})
                rows.append(f)
    df = pd.DataFrame(rows)
    df.to_csv(out_csv, index=False)
    print("saved", len(df), "rows to", out_csv)


def calibrate(csv_path, data, out_json):
    """Learns the warn and rot limits for every food and feature from Fresh images only."""
    import pandas as pd
    df = pd.read_csv(csv_path)
    thr, report = {}, []
    for food, cfg in data["foods"].items():
        fresh = df[(df["food"] == food) & (df["label"] == "Fresh")]
        if len(fresh) < SETTINGS["min_fresh_images"]:
            print(f"{food}: only {len(fresh)} Fresh rows, skipped")
            continue
        rules = cfg["rules"] + data.get("global_rules", [])
        used = {c["f"] for r in rules for c in r["all"]}
        t = {}
        for f in used:
            if f not in fresh.columns:
                continue
            vals = fresh[f].dropna()
            if len(vals) >= SETTINGS["min_fresh_images"]:
                t[f] = {"warn": float(np.percentile(vals, SETTINGS["warn_pct"])),
                        "rot": float(np.percentile(vals, SETTINGS["rot_pct"]))}
        t["_fresh_stats"] = {f: {"mean": float(fresh[f].mean()), "std": float(fresh[f].std())}
                             for f in ("sat_mean", "sat_std", "gloss") if f in fresh.columns}
        thr[food] = t

        # How well each hard rotten rule works on your own data.
        for r in cfg["rules"]:
            if r["type"] != "hard_rotten":
                continue
            def hit(sub):
                if len(sub) == 0:
                    return None
                ok = np.ones(len(sub), bool)
                for c in r["all"]:
                    lim = t.get(c["f"], {}).get(c["t"])
                    ok &= (sub[c["f"]].values > lim) if lim is not None else False
                return float(ok.mean())
            rot = df[(df["food"] == food) & (df["label"] == ROTTEN_LABEL)]
            report.append({"food": food, "rule": r["id"],
                           "fresh_flagged": hit(fresh), "rotten_caught": hit(rot),
                           "n_fresh": len(fresh), "n_rotten": len(rot)})
    with open(out_json, "w") as fh:
        json.dump(thr, fh, indent=1)
    pd.DataFrame(report).to_csv(os.path.splitext(out_json)[0] + "_rule_report.csv", index=False)
    print("saved limits to", out_json, "and the rule report next to it")


def fit_warn_penalty(df_days, data, thresholds):
    """Optional. If your table has a days_left column, finds the warn_penalty with the lowest MAE."""
    best = None
    for p in np.arange(0.5, 1.0001, 0.05):
        SETTINGS["warn_penalty"] = float(p)
        errs = []
        for _, row in df_days.iterrows():
            feats = {k: row[k] for k in IMAGE_FEATURES if k in row}
            out = apply_rules(row["food"], feats,
                              {"label": row["model_label"], "days": row["model_days"],
                               "probs": {row["model_label"]: 1.0}}, data, thresholds)
            errs.append(abs(out["days"] - row["days_left"]))
        mae = float(np.mean(errs))
        if best is None or mae < best[1]:
            best = (float(p), mae)
    SETTINGS["warn_penalty"] = best[0]
    return best


# ----------------------------------------------------------------------------
def _demo():
    """Makes a fake banana with many freckles, then a fake banana with one big black patch."""
    data = load_rules()
    rng = np.random.default_rng(0)
    thresholds = {"banana": {}}

    def fake(kind):
        img = np.full((300, 300, 3), 235, np.uint8)
        cv2.ellipse(img, (150, 150), (110, 55), 20, 0, 360, (40, 210, 240), -1)   # yellow body (BGR)
        for _ in range(25 if kind == "freckles" else 5):
            x, y = rng.integers(70, 230), rng.integers(110, 190)
            cv2.circle(img, (int(x), int(y)), 2, (20, 40, 70), -1)
        if kind == "rotten":
            cv2.circle(img, (150, 150), 35, (10, 20, 30), -1)
        return img

    rows = []
    for _ in range(40):
        f = extract_features(fake("freckles"))
        if f:
            rows.append(f)
    import pandas as pd
    fresh = pd.DataFrame(rows)
    for feat in {c["f"] for r in data["foods"]["banana"]["rules"] for c in r["all"]}:
        thresholds["banana"][feat] = {"warn": float(np.percentile(fresh[feat], 90)),
                                      "rot": float(np.percentile(fresh[feat], 99))}
    for kind in ("freckles", "rotten"):
        f = extract_features(fake(kind))
        out = apply_rules("banana", f, {"label": "Fresh", "probs": {"Fresh": 0.8, "Rotten": 0.2}, "days": 4.0},
                          data, thresholds)
        print(kind, "->", out["label"], out["days"], out["fired"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "validate":
        probs = validate_rules(load_rules())
        print("OK. No problems found." if not probs else "\n".join(probs))
    elif cmd == "features":
        build_feature_table(sys.argv[2], sys.argv[3], load_rules())
    elif cmd == "calibrate":
        calibrate(sys.argv[2], load_rules(), sys.argv[3])
    elif cmd == "demo":
        _demo()
    else:
        print(__doc__)
