"""
poothan_inspectors.py
=====================
Pass 3 (species-specific inspectors), Pass 4 helpers (arbitration) and
Pass 5 (multimodal Arrhenius fusion) for POOTHAN.

Design rules
------------
* RULE 5: nothing here is shared between species except *generic image
  primitives* (masks, texture statistics). Every threshold lives in a
  per-species DEFAULTS dict and every kinetic constant in a per-species
  SpeciesKinetics entry. Unknown species RAISE -- there is no fallback.
* Inspectors never return a final verdict on shelf life. They return
  `Flag`s tagged with the Pass-4 tiers (hard_rotten | soft_rotten |
  warning | protect) plus raw metrics, so rule_engine.py stays the single
  decision point.
* ALL numeric thresholds are first-guess defaults. They are exposed via
  `params=` so they can be moved into thresholds.json and calibrated on
  labelled images. Treat them as starting points, not validated values.

Conventions: images are RGB uint8. bbox = (x, y, w, h) in pixels.
OpenCV HSV: H in [0,179], S,V in [0,255]. Lab: L in [0,100], a/b centred 0.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Set, Tuple

import cv2
import numpy as np

BBox = Tuple[int, int, int, int]


# =============================================================================
# 0. Result containers
# =============================================================================
@dataclass
class Flag:
    rule_id: str
    tier: str                      # hard_rotten | soft_rotten | warning | protect | hazard
    message: str
    multiplier: float = 1.0        # only meaningful for tier == "warning"
    evidence: Dict[str, float] = field(default_factory=dict)


@dataclass
class InspectionResult:
    species: str
    verdict: str
    flags: List[Flag]
    metrics: Dict[str, float]
    notes: List[str] = field(default_factory=list)
    debug_masks: Dict[str, np.ndarray] = field(default_factory=dict)

    @property
    def warning_multiplier(self) -> float:
        m = 1.0
        for f in self.flags:
            if f.tier == "warning":
                m *= f.multiplier
        return max(m, 0.2)


# =============================================================================
# 1. Generic image primitives (no species knowledge in this section)
# =============================================================================
def _crop(img: np.ndarray, bbox: Optional[BBox] = None) -> np.ndarray:
    h, w = img.shape[:2]
    if bbox is None or bbox == (0, 0, w, h) or len(bbox) != 4:
        return np.ascontiguousarray(img)
    x, y, bw, bh = (int(v) for v in bbox)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + bw), min(h, y + bh)
    if x1 - x0 < 16 or y1 - y0 < 16:
        return np.ascontiguousarray(img)
    return np.ascontiguousarray(img[y0:y1, x0:x1])


def _lab(rgb: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    lab[..., 0] *= 100.0 / 255.0
    lab[..., 1] -= 128.0
    lab[..., 2] -= 128.0
    return lab


def _largest_component(mask: np.ndarray) -> np.ndarray:
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    if n <= 1:
        return mask.astype(bool)
    k = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return lbl == k


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    cnts, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    out = np.zeros(mask.shape, np.uint8)
    cv2.drawContours(out, cnts, -1, 1, -1)
    return out.astype(bool)


def _dilate(mask: np.ndarray, px: int) -> np.ndarray:
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    return cv2.dilate(mask.astype(np.uint8), k).astype(bool)


def _erode(mask: np.ndarray, px: int) -> np.ndarray:
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    return cv2.erode(mask.astype(np.uint8), k).astype(bool)


def _clip01(x: float) -> float:
    return float(min(1.0, max(0.0, x)))


def _ramp(x: float, lo: float, hi: float) -> float:
    """0 at/below lo, 1 at/above hi, linear between."""
    return _clip01((x - lo) / (hi - lo)) if hi > lo else float(x >= hi)


def safe_foreground_mask(
    roi_rgb: np.ndarray, fg_mask: Optional[np.ndarray] = None
) -> Tuple[np.ndarray, str]:
    """
    Foreground mask with GrabCut bleed safeguards. Returns (mask, method).

    Safeguards against 'brown potato on wooden table' / 'green cucumber on
    green board':
      1. border ring is hard background; its median Lab colour marks look-alike
         pixels as probable background;
      2. a central ellipse is hard foreground (prevents GrabCut from eating
         the object when colours are similar);
      3. result is validated (area fraction, convexity). If it fails we fall
         back to a conservative inscribed ellipse instead of trusting a bled
         mask. A bad mask is worse than a coarse one.
    """
    h, w = roi_rgb.shape[:2]
    if fg_mask is not None:
        m = fg_mask.astype(bool)
        if m.shape != (h, w):
            raise ValueError("fg_mask must match the cropped ROI shape")
        return _largest_component(m), "provided"

    ell = np.zeros((h, w), np.uint8)
    cv2.ellipse(ell, (w // 2, h // 2), (int(w * 0.46), int(h * 0.46)), 0, 0, 360, 1, -1)
    core = np.zeros((h, w), np.uint8)
    cv2.ellipse(core, (w // 2, h // 2), (int(w * 0.22), int(h * 0.22)), 0, 0, 360, 1, -1)

    fallback = _erode(ell.astype(bool), max(1, int(0.04 * min(h, w))))
    try:
        scale = min(1.0, 320.0 / max(h, w))
        small = cv2.resize(roi_rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA) if scale < 1 else roi_rgb
        sh, sw = small.shape[:2]
        lab = _lab(small)
        t = max(2, int(0.06 * min(sh, sw)))
        ring = np.zeros((sh, sw), bool)
        ring[:t] = ring[-t:] = True
        ring[:, :t] = ring[:, -t:] = True
        de = np.linalg.norm(lab - np.median(lab[ring], axis=0), axis=2)

        ell_s = cv2.resize(ell, (sw, sh), interpolation=cv2.INTER_NEAREST).astype(bool)
        core_s = cv2.resize(core, (sw, sh), interpolation=cv2.INTER_NEAREST).astype(bool)
        gc = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
        gc[ell_s] = cv2.GC_PR_FGD
        gc[(de < 6) & ~core_s] = cv2.GC_PR_BGD
        gc[ring] = cv2.GC_BGD
        gc[core_s] = cv2.GC_FGD
        bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(cv2.cvtColor(small, cv2.COLOR_RGB2BGR), gc, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
        m = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = _fill_holes(_largest_component(m.astype(bool)))
        m = cv2.resize(m.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
        frac = m.mean()
        hull_area = cv2.contourArea(cv2.convexHull(np.column_stack(np.nonzero(m.T)).astype(np.int32))) if m.any() else 1
        solidity = m.sum() / max(hull_area, 1.0)
        if 0.20 <= frac <= 0.97 and solidity >= 0.80:
            return m, "grabcut"
    except cv2.error:
        pass
    return fallback, "ellipse_fallback"


def glare_mask(rgb: np.ndarray, v_min: int = 245, s_max: int = 40, grow: int = 3) -> np.ndarray:
    """
    Specular highlights: clipped (near-255) AND near-neutral pixels, grown a
    little to cover the soft shoulder of the highlight.
    """
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    core = (hsv[..., 2] >= v_min) & (hsv[..., 1] <= s_max)
    return _dilate(core, grow) if core.any() else core


def shadow_mask(rgb: np.ndarray, fg: np.ndarray, l_ratio: float = 0.62, hue_tol_rad: float = 0.35) -> np.ndarray:
    """
    Cast-shadow candidates: darker than the object's median lightness but with
    the SAME chromatic direction (a*,b* angle) and low internal texture.
    """
    lab = _lab(rgb)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    if fg.sum() < 50:
        return np.zeros_like(fg)
    med_l = np.median(L[fg])
    ang = np.arctan2(b, a)
    med_ang = np.arctan2(np.median(b[fg]), np.median(a[fg]))
    dang = np.abs(np.angle(np.exp(1j * (ang - med_ang))))
    smooth = local_std(L * 2.55, 7) < 6.0
    return fg & (L < l_ratio * med_l) & (dang < hue_tol_rad) & smooth


def local_std(gray: np.ndarray, k: int = 5) -> np.ndarray:
    g = gray.astype(np.float32)
    mu = cv2.boxFilter(g, -1, (k, k))
    return np.sqrt(np.maximum(cv2.boxFilter(g * g, -1, (k, k)) - mu * mu, 0.0))


def _fuzz_features(L: np.ndarray, region: np.ndarray, base: np.ndarray, s1: float = 0.8, s2: float = 2.2) -> Dict[str, float]:
    """
    Texture descriptors separating smooth haze from fuzzy / fibrous growth.
      tex_ratio : local-std inside region / local-std of the clean surface
      dog_energy: mean |DoG| band-pass energy (fine-scale frequency content)
      orient_ent: entropy of gradient orientations
    """
    out = dict(tex_ratio=1.0, dog_energy=0.0, orient_ent=0.0)
    if region.sum() < 30:
        return out
    g = (L * 2.55).astype(np.float32)
    ls = local_std(g, 5)
    base_tex = float(np.mean(ls[base])) if base.sum() > 30 else 2.0
    out["tex_ratio"] = float(np.mean(ls[region]) / max(base_tex, 1.0))
    gn = g / 255.0
    dog = cv2.GaussianBlur(gn, (0, 0), s1) - cv2.GaussianBlur(gn, (0, 0), s2)
    out["dog_energy"] = float(np.mean(np.abs(dog[region])))
    sm = cv2.GaussianBlur(g, (0, 0), 1.0)
    gx, gy = cv2.Sobel(sm, cv2.CV_32F, 1, 0), cv2.Sobel(sm, cv2.CV_32F, 0, 1)
    mag = np.hypot(gx, gy)
    sel = _dilate(region, 2) & (mag > 6.0)
    if sel.sum() >= 40:
        ang = np.mod(np.arctan2(gy, gx), np.pi)
        hist = np.histogram(ang[sel], bins=12, range=(0, np.pi), weights=mag[sel])[0]
        p = hist / max(hist.sum(), 1e-9)
        out["orient_ent"] = float(-(p * np.log(p + 1e-9)).sum() / math.log(12))
    return out


def _fuzz_score(f: Dict[str, float], p: Dict[str, float]) -> float:
    return float(np.mean([
        _ramp(f["tex_ratio"], p["fuzz_tex_lo"], p["fuzz_tex_hi"]),
        _ramp(f["dog_energy"], p["fuzz_dog_lo"], p["fuzz_dog_hi"]),
        _ramp(f["orient_ent"], p["fuzz_ent_lo"], p["fuzz_ent_hi"]),
    ]))


def _hue_dev(h: np.ndarray, h0: float) -> np.ndarray:
    d = np.abs(h.astype(np.float32) - h0)
    return np.minimum(d, 180.0 - d)


def _components(mask: np.ndarray, min_area: int):
    n, lbl, stats, cent = cv2.connectedComponentsWithStats(mask.astype(np.uint8), 8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            yield i, (lbl == i), int(stats[i, cv2.CC_STAT_AREA]), cent[i]


def _circularity(comp: np.ndarray) -> float:
    cnts, _ = cv2.findContours(comp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return 0.0
    c = max(cnts, key=cv2.contourArea)
    per = cv2.arcLength(c, True)
    return float(4 * math.pi * cv2.contourArea(c) / (per * per + 1e-9))


# =============================================================================
# 2. POTATO -- Sprouts (Solanine), Black Scurf (Rhizoctonia), Greening
# =============================================================================
POTATO_DEFAULTS = dict(
    green_h=(35, 85), green_s_min=35, green_v_min=40, green_warn_pct=2.0,
    dark_v_max=58, dark_d_l=35.0, mole_min_px=8, mole_max_frac=0.15,
    mole_warn_count=2, mole_warn_pct=1.8,
    protrusion_rel_depth=0.025, protrusion_min_px=3.5,
    bud_v_min=175, bud_s_max=60, bud_min_px=10, bud_max_px=500,
)


def inspect_potato_condition(
    enhanced_rgb: np.ndarray, bbox: Optional[BBox] = None,
    fg_mask: Optional[np.ndarray] = None, params: Optional[dict] = None,
) -> InspectionResult:
    """
    Solanum tuberosum.
    Tubers do NOT undergo climacteric ripening and NEVER develop sweet 'sugar freckles'.
    """
    p = {**POTATO_DEFAULTS, **(params or {})}
    roi = _crop(enhanced_rgb, bbox)
    fg, seg = safe_foreground_mask(roi, fg_mask)
    glare = glare_mask(roi)
    valid = fg & ~glare
    notes = [f"segmentation={seg}"]
    if valid.sum() < 200:
        return InspectionResult("potato", "insufficient_data", [], {}, notes)

    hsv, lab = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV), _lab(roi)
    H, S, V, L = hsv[..., 0], hsv[..., 1], hsv[..., 2], lab[..., 0]
    shadow = shadow_mask(roi, fg)
    n_valid = float(valid.sum())

    # 1. Greening (Light exposure -> solanine glycoalkaloids)
    green_mask = valid & (H >= p["green_h"][0]) & (H <= p["green_h"][1]) & (S >= p["green_s_min"]) & (V >= p["green_v_min"])
    green_pct = float(green_mask.sum() / n_valid * 100.0)
    has_greening = green_pct >= p["green_warn_pct"]

    # 2. Dark Moles / Black Scurf (Rhizoctonia solani) / Pathological lesions
    med_l = float(np.median(L[valid]))
    dark_mask = valid & ~shadow & ((V < p["dark_v_max"]) | (L < med_l - p["dark_d_l"]))
    dark_pct = float(dark_mask.sum() / n_valid * 100.0)

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(dark_mask.astype(np.uint8), connectivity=8)
    mole_count = sum(1 for i in range(1, num_labels) if p["mole_min_px"] <= stats[i, cv2.CC_STAT_AREA] <= int(n_valid * p["mole_max_frac"]))
    has_black_moles = (mole_count >= p["mole_warn_count"]) or (dark_pct >= p["mole_warn_pct"])

    # 3. Sprout Germination Detection (Contour defects + surface bud nodules)
    cnts, _ = cv2.findContours(fg.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    sprout_protrusions = 0
    solidity = 1.0
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        area_c = cv2.contourArea(c)
        hull_idx = cv2.convexHull(c, returnPoints=False)
        hull_area = cv2.contourArea(cv2.convexHull(c))
        if hull_area > 0:
            solidity = area_c / hull_area
        if hull_idx is not None and len(hull_idx) > 3 and len(c) > 3:
            try:
                defects = cv2.convexityDefects(c, hull_idx)
                if defects is not None:
                    min_depth = max(p["protrusion_min_px"], math.sqrt(area_c) * p["protrusion_rel_depth"])
                    for d_idx in range(defects.shape[0]):
                        d_val = defects[d_idx, 3] if defects.ndim == 2 else defects[d_idx, 0, 3]
                        if d_val / 256.0 > min_depth:
                            sprout_protrusions += 1
            except Exception:
                pass

    bud_mask = valid & (V > p["bud_v_min"]) & (S < p["bud_s_max"])
    num_buds, _, bud_stats, _ = cv2.connectedComponentsWithStats(bud_mask.astype(np.uint8))
    bud_count = sum(1 for i in range(1, num_buds) if p["bud_min_px"] <= bud_stats[i, cv2.CC_STAT_AREA] <= p["bud_max_px"])

    sprout_score = sprout_protrusions + bud_count
    has_sprouts = (sprout_score >= 1) or (solidity < 0.94)
    sprout_severity = "severe" if (sprout_score >= 3 or sprout_protrusions >= 3 or solidity < 0.90) else ("moderate" if sprout_score >= 2 or sprout_protrusions >= 2 else ("early" if has_sprouts else "none"))

    skin_health_pct = max(0.0, 100.0 - min(100.0, dark_pct + green_pct))
    metrics = dict(
        green_pct=green_pct, dark_pct=dark_pct, mole_count=float(mole_count),
        sprout_score=float(sprout_score), sprout_protrusions=float(sprout_protrusions),
        bud_count=float(bud_count), solidity=float(solidity), skin_health_pct=skin_health_pct
    )
    flags: List[Flag] = []

    if has_greening:
        flags.append(Flag("POTATO_SOLANINE_GREENING", "hazard",
                          f"Green surface skin ({green_pct:.1f}%): prolonged light exposure indicates toxic solanine glycoalkaloids",
                          evidence=dict(green_pct=green_pct)))
    if sprout_severity == "severe":
        flags.append(Flag("POTATO_SPROUTING_SEVERE", "soft_rotten",
                          "Heavy sprout elongation: advanced senescence, carbohydrate depletion, high solanine concentration",
                          evidence=dict(sprout_score=sprout_score)))
    elif has_sprouts:
        flags.append(Flag("POTATO_SPROUTING_WARN", "warning",
                          f"Sprouts emerging at eyes ({sprout_score} protrusions): tuber is aging and synthesizing glycoalkaloids",
                          0.65, evidence=dict(sprout_score=sprout_score)))
    if has_black_moles:
        flags.append(Flag("POTATO_BLACK_SCURF_WARN", "warning",
                          f"Discrete black moles / sclerotia ({mole_count} spots, {dark_pct:.1f}% area): Rhizoctonia solani black scurf or scab",
                          0.80, evidence=dict(mole_count=mole_count, dark_pct=dark_pct)))

    if not has_sprouts and not has_black_moles and not has_greening:
        flags.append(Flag("POTATO_FRESH_PROTECT", "protect", "Clean, dormant, smooth periderm without sprouts or scurf"))
        verdict = "fresh"
    elif has_sprouts and has_black_moles:
        verdict = "sprouted_and_blemished"
    elif has_sprouts:
        verdict = "sprouted"
    elif has_black_moles:
        verdict = "blemished_scurf"
    elif has_greening:
        verdict = "greened"
    else:
        verdict = "clean"

    return InspectionResult("potato", verdict, flags, metrics, notes,
                            dict(green=green_mask, dark=dark_mask, glare=glare, shadow=shadow))


# =============================================================================
# 3. GRAPE -- epicuticular bloom vs Botrytis cinerea
# =============================================================================
GRAPE_DEFAULTS = dict(
    d_l=10.0, chroma_cap=30.0, chroma_frac=0.70, min_cov=0.02,
    fuzz_tex_lo=1.2, fuzz_tex_hi=3.0, fuzz_dog_lo=0.010, fuzz_dog_hi=0.040,
    fuzz_ent_lo=0.55, fuzz_ent_hi=0.90,
    fuzzy_hit=0.60, hue_dev=16.0, collapse_s_min=45, min_collapse_frac=0.015,
    halo_px=9, collapse_adj_hit=0.12, hard_fuzzy=0.85, hard_collapse_adj=0.25,
)


def inspect_grape_bloom_vs_mold(
    enhanced_rgb: np.ndarray, bbox: Optional[BBox] = None,
    fg_mask: Optional[np.ndarray] = None, params: Optional[dict] = None,
) -> InspectionResult:
    """
    Vitis vinifera: harmless waxy bloom vs grey mould (Botrytis cinerea).
    """
    p = {**GRAPE_DEFAULTS, **(params or {})}
    roi = _crop(enhanced_rgb, bbox)
    fg, seg = safe_foreground_mask(roi, fg_mask)
    glare = glare_mask(roi)
    valid = fg & ~glare
    notes = [f"segmentation={seg}", f"glare_px_frac={glare[fg].mean():.3f}" if fg.any() else "glare=n/a"]
    if valid.sum() < 200:
        return InspectionResult("grape", "insufficient_data", [], {}, notes)

    hsv, lab = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV), _lab(roi)
    L = lab[..., 0]
    chroma = np.hypot(lab[..., 1], lab[..., 2])
    shadow = shadow_mask(roi, fg)

    l_skin = np.percentile(L[valid], 25)
    c_skin = np.percentile(chroma[valid], 75)
    cand = valid & ~shadow & (L > l_skin + p["d_l"]) & (chroma < min(p["chroma_frac"] * c_skin, p["chroma_cap"]))
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    cov = float(cand.sum() / valid.sum())

    base = valid & ~_dilate(cand, 3) & ~shadow
    feats = _fuzz_features(L, cand, base) if cov >= p["min_cov"] else dict(tex_ratio=1.0, dog_energy=0.0, orient_ent=0.0)
    fuzz = _fuzz_score(feats, p) if cov >= p["min_cov"] else 0.0

    h0 = float(np.median(hsv[..., 0][valid]))
    collapse = (valid & ~cand & ~shadow & (_hue_dev(hsv[..., 0], h0) > p["hue_dev"])
                & (hsv[..., 1] > p["collapse_s_min"]) & (hsv[..., 2] < 200))
    collapse = cv2.morphologyEx(collapse.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    keep = np.zeros_like(collapse)
    for _, comp, _, _ in _components(collapse, int(p["min_collapse_frac"] * fg.sum())):
        keep |= comp
    collapse = keep
    collapse_frac = float(collapse.sum() / valid.sum())
    ring = _dilate(cand, int(p["halo_px"])) & ~cand
    collapse_adj = float((collapse & ring).sum() / max(ring.sum(), 1)) if cov >= p["min_cov"] else 0.0

    metrics = dict(haze_coverage=cov, fuzz_score=fuzz, collapse_frac=collapse_frac,
                   collapse_adjacent=collapse_adj, **feats)
    flags: List[Flag] = []
    fuzzy = fuzz >= p["fuzzy_hit"]
    collapsed = collapse_adj >= p["collapse_adj_hit"] or collapse_frac >= 3 * p["min_collapse_frac"]

    if fuzzy:
        flags.append(Flag("GRAPE_BOTRYTIS_FUZZ", "soft_rotten",
                          "Fuzzy filamentous grey/white growth on berry (Botrytis cinerea pattern)", evidence=dict(fuzz=fuzz)))
    if collapsed:
        flags.append(Flag("GRAPE_TISSUE_COLLAPSE", "soft_rotten",
                          "Browned / slipped skin adjacent to haze (tissue collapse)",
                          evidence=dict(collapse_adj=collapse_adj, collapse_frac=collapse_frac)))
    if fuzz >= p["hard_fuzzy"] and collapse_adj >= p["hard_collapse_adj"]:
        flags.append(Flag("GRAPE_BOTRYTIS_CONFIRMED", "hard_rotten",
                          "Strong fuzzy growth co-located with collapsed tissue", evidence=dict(fuzz=fuzz, adj=collapse_adj)))

    if cov >= p["min_cov"] and not fuzzy and not collapsed:
        flags.append(Flag("GRAPE_BLOOM_PROTECT", "protect",
                          "Smooth, uniform waxy bloom over intact skin: harmless; do not call rotten",
                          evidence=dict(cov=cov, fuzz=fuzz)))
        verdict = "natural_bloom"
    elif fuzzy and collapsed:
        verdict = "botrytis_suspected_confirmed"
    elif fuzzy or collapsed:
        verdict = "botrytis_possible"
    else:
        verdict = "clean"
    return InspectionResult("grape", verdict, flags, metrics, notes,
                            dict(candidate=cand, collapse=collapse, glare=glare, shadow=shadow))


# =============================================================================
# 4. CARROT -- white blush (dehydration) vs Sclerotinia white mould, crown rot
# =============================================================================
CARROT_DEFAULTS = dict(
    variety="orange",
    blush_hue=(3, 28), blush_s=(25, 100), blush_d_l=6.0,
    opaque_s_max=32, opaque_v_min=165, min_opaque=0.01, min_blush=0.08, strong_blush=0.25,
    fuzz_tex_lo=1.2, fuzz_tex_hi=3.0, fuzz_dog_lo=0.010, fuzz_dog_hi=0.040,
    fuzz_ent_lo=0.55, fuzz_ent_hi=0.90, fuzzy_hit=0.55,
    sclerotium_v_max=60, sclerotium_area=(8, 0.015), sclerotium_circ=0.55,
    dark_v_max=115, dark_s_min=70, dark_d_l=15.0, lesion_min=0.02,
    crown_frac=0.22, crown_dark_soft=0.15, crown_dark_hard=0.35,
)


def _crown_region(fg: np.ndarray, frac: float) -> np.ndarray:
    ys, xs = np.nonzero(fg)
    if not len(xs):
        return np.zeros(fg.shape, bool)
    pts = np.column_stack([xs, ys]).astype(np.float32)
    mu = pts.mean(0)
    cov = np.cov((pts - mu).T)
    if cov.shape != (2, 2) or np.isnan(cov).any():
        return np.zeros(fg.shape, bool)
    evals, evecs = np.linalg.eigh(cov)
    axis, perp = evecs[:, 1], evecs[:, 0]
    t, s = (pts - mu) @ axis, (pts - mu) @ perp
    lo, hi = float(t.min()), float(t.max())
    span = max(hi - lo, 1.0)
    first, last = t < lo + 0.25 * span, t > hi - 0.25 * span
    w_first = np.ptp(s[first]) if first.any() else 0
    w_last = np.ptp(s[last]) if last.any() else 0
    sel = (t > hi - frac * span) if w_last >= w_first else (t < lo + frac * span)
    out = np.zeros(fg.shape, bool)
    out[ys[sel], xs[sel]] = True
    return out


def inspect_carrot_condition(
    enhanced_rgb: np.ndarray, bbox: Optional[BBox] = None,
    fg_mask: Optional[np.ndarray] = None, params: Optional[dict] = None,
) -> InspectionResult:
    """
    Daucus carota (orange-rooted varieties).
    """
    p = {**CARROT_DEFAULTS, **(params or {})}
    if p["variety"] != "orange":
        return InspectionResult("carrot", "abstained_non_orange_variety", [], {},
                                ["white-blush logic only valid for orange-rooted varieties (Rule 5)"])
    roi = _crop(enhanced_rgb, bbox)
    fg, seg = safe_foreground_mask(roi, fg_mask)
    glare = glare_mask(roi)
    valid = fg & ~glare
    notes = [f"segmentation={seg}"]
    if valid.sum() < 200:
        return InspectionResult("carrot", "insufficient_data", [], {}, notes)

    hsv, lab = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV), _lab(roi)
    H, S, V, L = hsv[..., 0], hsv[..., 1], hsv[..., 2], lab[..., 0]
    shadow = shadow_mask(roi, fg)
    orange = valid & (H >= p["blush_hue"][0]) & (H <= p["blush_hue"][1]) & (S > 100)
    body_l = float(np.median(L[orange])) if orange.any() else float(np.median(L[valid]))

    opaque = valid & (S < p["opaque_s_max"]) & (V > p["opaque_v_min"])
    opaque = cv2.morphologyEx(opaque.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    opaque = cv2.morphologyEx(opaque, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    pale = (valid & ~opaque & (H >= p["blush_hue"][0]) & (H <= p["blush_hue"][1])
            & (S >= p["blush_s"][0]) & (S <= p["blush_s"][1]) & (L > body_l + p["blush_d_l"]))
    pale = cv2.morphologyEx(pale.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)

    n_valid = valid.sum()
    opaque_cov, blush_cov = float(opaque.sum() / n_valid), float(pale.sum() / n_valid)
    clean_base = valid & ~_dilate(opaque | pale, 3) & ~shadow
    f_op = _fuzz_features(L, opaque, clean_base) if opaque_cov >= p["min_opaque"] else dict(tex_ratio=1.0, dog_energy=0.0, orient_ent=0.0)
    f_pa = _fuzz_features(L, pale, clean_base) if blush_cov >= p["min_blush"] else dict(tex_ratio=1.0, dog_energy=0.0, orient_ent=0.0)
    fuzz_op = _fuzz_score(f_op, p) if opaque_cov >= p["min_opaque"] else 0.0
    fuzz_pa = _fuzz_score(f_pa, p) if blush_cov >= p["min_blush"] else 0.0

    dark = valid & ~shadow & (V < p["sclerotium_v_max"])
    near_white = _dilate(opaque, 7)
    n_scl = 0
    amin, amax = p["sclerotium_area"][0], p["sclerotium_area"][1] * fg.sum()
    for _, comp, area, _ in _components(dark, int(amin)):
        if area <= amax and _circularity(comp) >= p["sclerotium_circ"] and (comp & near_white).any():
            n_scl += 1

    lesion = (valid & ~shadow & (V < p["dark_v_max"]) & (S > p["dark_s_min"]) & (H <= 25) & (L < body_l - p["dark_d_l"]))
    lesion = cv2.morphologyEx(lesion.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    lesion_big = np.zeros_like(lesion)
    for _, comp, _, _ in _components(lesion, int(p["lesion_min"] * fg.sum())):
        lesion_big |= comp
    lesion_frac = float(lesion_big.sum() / n_valid)

    crown = _crown_region(fg, p["crown_frac"]) & ~glare
    n_crown = max(int(crown.sum()), 1)
    crown_dark = float(((lesion_big | (V < 70)) & crown & ~shadow).sum() / n_crown)
    crown_white = float((opaque & crown).sum() / n_crown)
    crown_green = float((((H >= 35) & (H <= 85) & (S > 40)) & crown).sum() / n_crown)

    metrics = dict(opaque_cov=opaque_cov, blush_cov=blush_cov, fuzz_opaque=fuzz_op, fuzz_blush=fuzz_pa,
                   sclerotia=float(n_scl), lesion_frac=lesion_frac, crown_dark=crown_dark,
                   crown_white=crown_white, crown_green=crown_green)
    flags: List[Flag] = []
    mold = opaque_cov >= p["min_opaque"] and fuzz_op >= p["fuzzy_hit"]
    if mold and n_scl >= 1:
        flags.append(Flag("CARROT_SCLEROTINIA", "hard_rotten",
                          "Opaque cottony white growth with black sclerotia (Sclerotinia white mould)",
                          evidence=dict(fuzz=fuzz_op, sclerotia=n_scl)))
    elif mold:
        flags.append(Flag("CARROT_WHITE_MOLD_FUZZ", "soft_rotten",
                          "Opaque fibrous white growth (possible Sclerotinia, no sclerotia seen yet)", evidence=dict(fuzz=fuzz_op)))
    elif opaque_cov >= p["min_opaque"]:
        flags.append(Flag("CARROT_OPAQUE_WHITE_SMOOTH", "warning",
                          "Smooth opaque white patches: residue, wax, or missed glare. Needs retake", 0.95,
                          evidence=dict(cov=opaque_cov)))
    if lesion_frac >= p["lesion_min"]:
        flags.append(Flag("CARROT_WET_LESION", "soft_rotten", "Dark wet-looking sunken lesion on root body",
                          evidence=dict(frac=lesion_frac)))
    if crown_dark >= p["crown_dark_hard"]:
        flags.append(Flag("CARROT_CROWN_ROT", "hard_rotten", "Extensive dark/wet tissue at crown end", evidence=dict(frac=crown_dark)))
    elif crown_dark >= p["crown_dark_soft"]:
        flags.append(Flag("CARROT_CROWN_DARK", "soft_rotten", "Dark tissue at crown end", evidence=dict(frac=crown_dark)))
    if crown_white >= 0.10 and fuzz_op >= p["fuzzy_hit"]:
        flags.append(Flag("CARROT_CROWN_MOLD", "soft_rotten", "Fuzzy white growth at crown", evidence=dict(frac=crown_white)))

    blush_ok = blush_cov >= p["min_blush"] and fuzz_pa < 0.30 and not mold and n_scl == 0 and lesion_frac < p["lesion_min"]
    if blush_ok:
        mult = 0.85 if blush_cov >= p["strong_blush"] else 0.93
        flags.append(Flag("CARROT_WHITE_BLUSH_PROTECT", "protect",
                          "Thin smooth pale-orange haze, orange hue preserved: superficial dehydration, not mould"))
        flags.append(Flag("CARROT_DEHYDRATION", "warning", "Surface dehydration: moisture loss accelerating", mult,
                          evidence=dict(blush=blush_cov)))
    if crown_green >= 0.3 and crown_dark < p["crown_dark_soft"]:
        flags.append(Flag("CARROT_GREEN_SHOULDER_PROTECT", "protect", "Green shoulder = sun-exposed chlorophyll; not rot"))

    if any(f.tier == "hard_rotten" for f in flags):
        verdict = "fungal_rot"
    elif sum(f.tier == "soft_rotten" for f in flags) >= 1:
        verdict = "rot_possible"
    elif blush_ok:
        verdict = "white_blush_dehydration"
    else:
        verdict = "clean"
    return InspectionResult("carrot", verdict, flags, metrics, notes,
                            dict(opaque=opaque, pale=pale, lesion=lesion_big, crown=crown, glare=glare, shadow=shadow))


# =============================================================================
# 5. CITRUS (sweet orange) -- regreening vs Penicillium vs stem-end rot
# =============================================================================
CITRUS_DEFAULTS = dict(
    orange_h=(5, 24), orange_s_min=110, green_h=(30, 90), green_s_min=55, green_v_min=50,
    min_patch=0.004, halo_px=8, halo_s_max=45, halo_v_min=165,
    sharp_lo=2.0, sharp_hi=8.0, tex_lo=1.2, tex_hi=2.5, mold_hit=0.60,
    dominant_green=0.60, dominant_orange_max=0.05, regreen_min=0.04,
    brown_v_max=130, brown_s_min=80, brown_soft=0.015, brown_hard=0.04, stem_radius_frac=0.35,
)


def inspect_citrus_condition(
    enhanced_rgb: np.ndarray, bbox: Optional[BBox] = None,
    fg_mask: Optional[np.ndarray] = None, stem_end_xy: Optional[Tuple[float, float]] = None,
    params: Optional[dict] = None,
) -> InspectionResult:
    """
    Citrus sinensis.
    """
    p = {**CITRUS_DEFAULTS, **(params or {})}
    roi = _crop(enhanced_rgb, bbox)
    fg, seg = safe_foreground_mask(roi, fg_mask)
    glare = glare_mask(roi)
    valid = fg & ~glare
    notes = [f"segmentation={seg}"]
    if valid.sum() < 200:
        return InspectionResult("citrus", "insufficient_data", [], {}, notes)

    hsv, lab = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV), _lab(roi)
    H, S, V, L = hsv[..., 0], hsv[..., 1], hsv[..., 2], lab[..., 0]
    shadow = shadow_mask(roi, fg)
    n_valid = float(valid.sum())

    orange = valid & (H >= p["orange_h"][0]) & (H <= p["orange_h"][1]) & (S >= p["orange_s_min"]) & ~shadow
    green = valid & ~shadow & (H >= p["green_h"][0]) & (H <= p["green_h"][1]) & (S >= p["green_s_min"]) & (V >= p["green_v_min"])
    green = cv2.morphologyEx(green.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    orange_frac, green_frac = float(orange.sum() / n_valid), float(green.sum() / n_valid)

    rind_ref = _erode(orange, 2) if orange.sum() > 100 else valid
    ls = local_std(L * 2.55, 5)
    rind_tex = max(float(np.mean(ls[rind_ref])), 1.0)
    rind_l = float(np.median(L[rind_ref]))
    glab = cv2.GaussianBlur(lab, (0, 0), 1.5)
    grad = np.zeros(L.shape, np.float32)
    for c in range(3):
        grad += np.hypot(cv2.Sobel(glab[..., c], cv2.CV_32F, 1, 0), cv2.Sobel(glab[..., c], cv2.CV_32F, 0, 1))
    grad /= 3.0

    patches = []
    for _, comp, area, cent in _components(green, int(p["min_patch"] * fg.sum())):
        ring = _dilate(comp, int(p["halo_px"])) & ~comp & fg & ~glare
        if ring.sum() < 20:
            continue
        halo = float(((S[ring] < p["halo_s_max"]) & (V[ring] > p["halo_v_min"])).mean())
        band = _dilate(comp, 3) & ~_erode(comp, 3)
        sharp = float(grad[band].mean()) if band.any() else 0.0
        tex = float(ls[comp].mean() / rind_tex)
        soaked = float(L[ring].mean() < rind_l - 8.0)
        hue_med = float(np.median(H[comp]))
        score = (0.40 * _ramp(halo, 0.0, 0.35) + 0.25 * _ramp(sharp, p["sharp_lo"], p["sharp_hi"])
                 + 0.20 * _ramp(tex, p["tex_lo"], p["tex_hi"]) + 0.15 * soaked)
        patches.append(dict(area=area, halo=halo, sharp=sharp, tex=tex, soaked=soaked, hue=hue_med,
                            score=score, circ=_circularity(comp)))
    worst = max(patches, key=lambda d: d["score"]) if patches else None

    brown = valid & ~shadow & (V < p["brown_v_max"]) & (S > p["brown_s_min"]) & (H <= 25) & (L < rind_l - 12)
    brown = cv2.morphologyEx(brown.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    brown_big, brown_frac, near_stem = np.zeros_like(brown), 0.0, False
    for _, comp, area, cent in _components(brown, int(0.005 * fg.sum())):
        brown_big |= comp
        if area / n_valid > brown_frac:
            brown_frac = area / n_valid
            if stem_end_xy is not None:
                radius = 0.5 * math.sqrt(4.0 * fg.sum() / math.pi)
                near_stem = math.hypot(cent[0] - stem_end_xy[0], cent[1] - stem_end_xy[1]) < p["stem_radius_frac"] * 2 * radius

    metrics = dict(orange_frac=orange_frac, green_frac=green_frac, n_green_patches=float(len(patches)),
                   brown_frac=float(brown_frac), brown_near_stem=float(near_stem), needs_sensor_arbitration=0.0)
    if worst:
        metrics.update({f"worst_{k}": float(v) for k, v in worst.items()})

    flags: List[Flag] = []
    if worst and worst["score"] >= p["mold_hit"] and worst["halo"] >= 0.10:
        sp = "P. italicum (blue-green)" if 75 <= worst["hue"] <= 100 else "P. digitatum (olive)"
        flags.append(Flag("CITRUS_PENICILLIUM", "hard_rotten",
                          f"Sharp powdery green lesion with white mycelial halo ({sp} pattern)", evidence=dict(score=worst["score"], halo=worst["halo"])))
        pattern = "mold_like"
    elif worst and worst["score"] >= p["mold_hit"]:
        flags.append(Flag("CITRUS_GREEN_MOLD_SUSPECT", "soft_rotten",
                          "Sharp, textured green patch without clear halo (early Penicillium?)", evidence=dict(score=worst["score"])))
        pattern = "mold_like"
    elif green_frac >= p["dominant_green"] and orange_frac < p["dominant_orange_max"]:
        pattern = "unripe_or_full_regreen"
        metrics["needs_sensor_arbitration"] = 1.0
        flags.append(Flag("CITRUS_GREEN_DOMINANT", "warning",
                          "Fully green rind: unripe vs completely regreened cannot be separated visually", 1.0))
    elif green_frac >= p["regreen_min"]:
        pattern = "regreening_pattern"
        gland_ok = (worst is None) or worst["tex"] >= 0.7
        if gland_ok:
            flags.append(Flag("CITRUS_REGREENING_PROTECT", "protect",
                              "Diffuse smooth green over intact rind texture, no halo: natural regreening; internal quality unaffected"))
    else:
        pattern = "none"

    if brown_frac >= p["brown_hard"] and near_stem:
        flags.append(Flag("CITRUS_STEM_END_ROT", "hard_rotten", "Large brown leathery decay at stem end (Diplodia/Phomopsis)", evidence=dict(frac=brown_frac)))
    elif brown_frac >= p["brown_soft"]:
        flags.append(Flag("CITRUS_BROWN_LESION", "soft_rotten",
                          "Brown decay-like lesion" + ("" if stem_end_xy is not None else " (stem end not localised)"), evidence=dict(frac=brown_frac)))

    if any(f.tier == "hard_rotten" for f in flags):
        verdict = "decay"
    elif any(f.tier == "soft_rotten" for f in flags):
        verdict = "decay_possible"
    else:
        verdict = {"regreening_pattern": "regreening", "unripe_or_full_regreen": "green_ambiguous"}.get(pattern, "clean")
    metrics["green_pattern_code"] = float(["none", "regreening_pattern", "unripe_or_full_regreen", "mold_like"].index(pattern))
    return InspectionResult("citrus", verdict, flags, metrics, notes,
                            dict(green=green, brown=brown_big, glare=glare, shadow=shadow))


# =============================================================================
# 6. Pass-4 arbitration (CNN  vs  rule engine)
# =============================================================================
@dataclass
class RuleOutcome:
    hard_ids: List[str] = field(default_factory=list)
    soft_ids: List[str] = field(default_factory=list)
    protect_ids: List[str] = field(default_factory=list)
    hazard_ids: List[str] = field(default_factory=list)   # toxins: solanine, aflatoxin, formalin ...
    warning_multiplier: float = 1.0


@dataclass
class VisualDecision:
    state: str                 # Fresh | Semi-fresh | Deteriorating | Spoiled | Unsafe | Uncertain
    d_vis: float               # consumed fraction of shelf life implied by vision, [0,1]
    evidence: str              # hazard | hard_rule | soft_rules | protected | cnn_only | uncertain_species
    confidence: float
    needs_review: bool = False
    reasons: List[str] = field(default_factory=list)


_CNN_CONSUMED = {"Fresh": 0.10, "Semi-fresh": 0.55, "Rotten": 1.00}


def ui_state(d: float) -> str:
    return "Fresh" if d < 0.25 else "Semi-fresh" if d < 0.55 else "Deteriorating" if d < 0.85 else "Spoiled"


def arbitrate_visual(
    probs: Dict[str, float], rules: RuleOutcome, species_conf: float, species_margin: float,
) -> VisualDecision:
    """
    Precedence (first match wins):
      P0 species gate  -> species-specific rules are void if Pass 1 is unsure
      P1 hazards       -> toxin / adulteration always wins (safety > everything)
      P2 hard rule     -> Spoiled, regardless of CNN confidence
      P3 >=2 soft      -> Spoiled
      P4 protect       -> cancels CNN-only 'Rotten' and a single soft flag
      P5 CNN           -> only evidence left; map to continuous d
    """
    reasons: List[str] = []
    species_ok = species_conf >= 0.60 and species_margin >= 0.15
    p_rot, p_adu = probs.get("Rotten", 0.0), probs.get("Adulterated (Formalin)", probs.get("Adulterated", 0.0))
    p3 = {k: probs.get(k, 0.0) for k in _CNN_CONSUMED}
    z = sum(p3.values()) or 1.0
    d_cnn = sum(_CNN_CONSUMED[k] * v / z for k, v in p3.items())
    conf = max(probs.values()) if probs else 0.0

    if p_adu >= 0.50:
        return VisualDecision("Unsafe", 1.0, "hazard", p_adu, True, ["formalin/adulteration classifier >= 0.5"])
    if not species_ok:
        reasons.append("Pass-1 species uncertain: species-specific rules voided, shelf-life interval widened")
        st = "Spoiled" if p_rot >= 0.90 else "Uncertain"
        return VisualDecision(st, d_cnn, "uncertain_species", 0.5 * conf, True, reasons)
    if rules.hazard_ids:
        return VisualDecision("Unsafe", 1.0, "hazard", 0.95, False, [f"hazard rules: {rules.hazard_ids}"])
    if rules.hard_ids:
        r = [f"hard rule(s) {rules.hard_ids} override CNN"]
        if p_rot < 0.5:
            r.append(f"CNN disagrees (p_rotten={p_rot:.2f}): logged for retraining")
        return VisualDecision("Spoiled", 1.0, "hard_rule", 0.9 if p_rot >= 0.5 else 0.75, p_rot < 0.5, r)
    if len(rules.soft_ids) >= 2:
        return VisualDecision("Spoiled", 1.0, "soft_rules", 0.85, False, [f"{len(rules.soft_ids)} soft rules: {rules.soft_ids}"])
    if rules.protect_ids:
        cap = 0.55
        if p_rot >= 0.5:
            reasons.append(f"protect {rules.protect_ids} cancels CNN-only rotten (p={p_rot:.2f}); capped at Semi-fresh, flagged for review")
        elif len(rules.soft_ids) == 1:
            reasons.append("single soft flag cancelled by protect rule")
        d = min(d_cnn, cap) if (p_rot >= 0.5 or rules.soft_ids) else d_cnn
        return VisualDecision(ui_state(d), d, "protected", 0.6 if p_rot >= 0.5 else 0.8, p_rot >= 0.5, reasons)

    d = d_cnn
    if len(rules.soft_ids) == 1:
        d = max(d, 0.55)
        reasons.append("one soft flag: floor at Semi-fresh/Deteriorating")
    if p_rot >= 0.90:
        return VisualDecision("Spoiled", 1.0, "cnn_only", 0.70, True, reasons + ["CNN-only rotten >= 0.90, no rule evidence"])
    if p_rot >= 0.60:
        d = max(d, 0.70)
        reasons.append("CNN rotten 0.6-0.9 without rule evidence: Deteriorating, not Spoiled")
    return VisualDecision(ui_state(d), d, "cnn_only", conf, False, reasons)


# =============================================================================
# 7. Pass-5 multimodal Arrhenius fusion
# =============================================================================
R_GAS = 8.314  # J mol-1 K-1


@dataclass(frozen=True)
class SpeciesKinetics:
    name: str
    sl_ref_days: float
    ea_kj_mol: float
    climacteric: bool
    eth_beta: float
    humidity_mode: str
    vpd_gamma: float
    visual_lag: float
    chill_temp_c: Optional[float] = None
    chill_hours_thr: float = 0.0
    eth_k_ppm: float = 1.0


KINETICS: Dict[str, SpeciesKinetics] = {
    "banana": SpeciesKinetics("banana", 6.0, 60.0, True, 1.5, "transpiration", 0.4, 1.0, 12.0, 24.0),
    "potato": SpeciesKinetics("potato", 60.0, 60.0, False, 0.0, "transpiration", 0.5, 0.5, None, 0.0),
    "grape": SpeciesKinetics("grape", 5.0, 65.0, False, 0.1, "transpiration", 0.8, 0.7, None, 0.0),
    "carrot": SpeciesKinetics("carrot", 8.0, 55.0, False, 0.3, "transpiration", 0.9, 0.7, None, 0.0),
    "orange": SpeciesKinetics("orange", 14.0, 60.0, False, 0.2, "transpiration", 0.5, 0.7, 3.0, 72.0),
    "apple": SpeciesKinetics("apple", 14.0, 60.0, True, 1.2, "transpiration", 0.3, 0.8, 1.0, 120.0),
    "tomato": SpeciesKinetics("tomato", 8.0, 60.0, True, 1.3, "transpiration", 0.6, 0.9, 10.0, 36.0),
    "cucumber": SpeciesKinetics("cucumber", 7.0, 58.0, False, 0.4, "transpiration", 0.8, 0.7, 8.0, 36.0),
    "bell_pepper": SpeciesKinetics("bell_pepper", 10.0, 55.0, False, 0.2, "transpiration", 0.7, 0.7, 7.0, 48.0),
    "capsicum": SpeciesKinetics("capsicum", 10.0, 55.0, False, 0.2, "transpiration", 0.7, 0.7, 7.0, 48.0),
}


def get_kinetics(species: str) -> SpeciesKinetics:
    norm = species.lower().strip().replace(" ", "_")
    try:
        return KINETICS[norm]
    except KeyError:
        raise KeyError(f"No kinetics for '{species}'. Rule 5: refusing to fall back on another species' constants.")


def arrhenius_rel_rate(t_c: float, ea_kj: float, t_ref_c: float = 20.0) -> float:
    t, tr = t_c + 273.15, t_ref_c + 273.15
    return math.exp(ea_kj * 1000.0 / R_GAS * (1.0 / tr - 1.0 / t))


def vpd_kpa(t_c: float, rh_pct: float) -> float:
    es = 0.6108 * math.exp(17.27 * t_c / (t_c + 237.3))
    return es * (1.0 - min(max(rh_pct, 0.0), 100.0) / 100.0)


def humidity_factor(kin: SpeciesKinetics, t_c: float, rh: float) -> float:
    if kin.humidity_mode == "transpiration":
        ref = vpd_kpa(20.0, 90.0)
        return float(np.clip(1.0 + kin.vpd_gamma * (vpd_kpa(t_c, rh) / ref - 1.0), 0.7, 2.5))
    return 1.0 + 0.12 * max(0.0, rh - 65.0) / 5.0


def ethylene_factor(kin: SpeciesKinetics, c_ppm: float) -> float:
    return 1.0 + kin.eth_beta * c_ppm / (c_ppm + kin.eth_k_ppm)


def total_rate(kin: SpeciesKinetics, t_c: float, rh: float, c_ppm: float) -> float:
    return arrhenius_rel_rate(t_c, kin.ea_kj_mol) * humidity_factor(kin, t_c, rh) * ethylene_factor(kin, c_ppm)


@dataclass
class SensorSample:
    t_hours: float
    temp_c: float
    rh_pct: float
    ethylene_ppm: float = 0.0


@dataclass
class ThermalDose:
    equiv_days: float
    elapsed_days: float
    chill_hours: float


def thermal_dose(kin: SpeciesKinetics, samples: Sequence[SensorSample]) -> ThermalDose:
    eq = chill = 0.0
    for a, b in zip(samples[:-1], samples[1:]):
        dt = b.t_hours - a.t_hours
        ka, kb = (total_rate(kin, s.temp_c, s.rh_pct, s.ethylene_ppm) for s in (a, b))
        eq += 0.5 * (ka + kb) * dt / 24.0
        if kin.chill_temp_c is not None and 0.5 * (a.temp_c + b.temp_c) < kin.chill_temp_c:
            chill += dt
    return ThermalDose(eq, (samples[-1].t_hours - samples[0].t_hours) / 24.0 if len(samples) > 1 else 0.0, chill)


@dataclass
class FusionResult:
    label: str
    regime: str
    d_final: float
    rsl_days: Optional[float]
    rsl_low: Optional[float]
    rsl_high: Optional[float]
    edible_safe: bool
    notes: List[str] = field(default_factory=list)


def fuse_shelf_life(
    kin: SpeciesKinetics, decision: VisualDecision, samples: Sequence[SensorSample], *,
    d_start: float = 0.10, log_coverage: float = 1.0, sensor_reliability: float = 0.9,
    warning_multiplier: float = 1.0, cnn_conf: float = 0.8, delta: float = 0.15,
    chilling_signature: Optional[float] = None,
) -> FusionResult:
    if decision.state in ("Unsafe", "Uncertain"):
        return FusionResult(decision.state, "no_estimate", decision.d_vis, None, None, None, False, decision.reasons)
    if decision.evidence in ("hard_rule", "soft_rules") or decision.state == "Spoiled":
        return FusionResult("Spoiled", "visual_confirmed_spoilage", 1.0, 0.0, 0.0, 0.0, False, decision.reasons)

    dose = thermal_dose(kin, samples)
    now = samples[-1]
    k_now = total_rate(kin, now.temp_c, now.rh_pct, now.ethylene_ppm)
    rho = float(np.clip(sensor_reliability * log_coverage, 0.0, 1.0))
    d_v = decision.d_vis
    d_s = float(np.clip(d_start + dose.equiv_days / kin.sl_ref_days, 0.0, 1.5))
    notes = list(decision.reasons)
    edible = True

    ci = (kin.chill_temp_c is not None and chilling_signature is not None
          and dose.chill_hours >= kin.chill_hours_thr and decision.evidence in ("cnn_only", "protected"))
    if ci:
        d_v = float(np.clip(0.30 + 0.5 * chilling_signature, 0.30, 0.70))
        decision = VisualDecision(decision.state, d_v, "protected", decision.confidence, False, decision.reasons)
        notes.append(f"chilling injury: {dose.chill_hours:.0f} h below {kin.chill_temp_c} C; blackening is cosmetic, cap d_v={d_v:.2f}")

    D = d_s - d_v
    sigma_d = 0.15
    if D > delta:
        regime = "latent_degradation"
        d = min(d_v + rho * kin.visual_lag * (D - delta), 0.85)
        notes.append(f"sensors imply {d_s:.2f} consumed vs visual {d_v:.2f}; raised to {d:.2f}")
    elif D < -delta:
        if decision.evidence in ("protected", "soft_rules", "hard_rule") or log_coverage < 0.999 or ci:
            regime, d = "visual_worse_confirmed", d_v
        else:
            regime = "visual_worse_cnn_only"
            d = d_v + 0.5 * rho * (1.0 - cnn_conf) * (D + delta)
            notes.append("CNN-only, sensors disagree: shrunk slightly toward sensors")
    else:
        regime = "consistent"
        sv = 0.12 if decision.evidence in ("protected", "soft_rules", "hard_rule") else 0.20
        w_v, w_s = 1.0 / sv ** 2, rho / 0.10 ** 2
        d = (w_v * d_v + w_s * d_s) / (w_v + w_s)
        sigma_d = math.sqrt(1.0 / (w_v + w_s))
    if ci:
        regime = "chilling_injury"
    d = float(np.clip(d, 0.0, 1.0))

    def rsl(dd: float, dt_c: float) -> float:
        k = total_rate(kin, now.temp_c + dt_c, now.rh_pct, now.ethylene_ppm)
        return max(0.0, kin.sl_ref_days * (1.0 - dd) / k * warning_multiplier)

    est = rsl(d, 0.0)
    low = rsl(min(1.0, d + 1.64 * sigma_d), +2.0)
    high = rsl(max(0.0, d - 1.64 * sigma_d), -2.0)
    label = ui_state(d) + (" (cosmetic chilling damage, edible)" if ci else "")
    return FusionResult(label, regime, d, est, low, high, edible, notes)
