import os
import glob
import json
import time
import cv2
import numpy as np
import pandas as pd
import sys

# Ensure backend directory is in path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
sys.path.append(BACKEND_DIR)

from app.services import rule_engine

def load_unicode_image(path):
    try:
        data_bytes = np.fromfile(path, dtype=np.uint8)
        return cv2.imdecode(data_bytes, cv2.IMREAD_COLOR)
    except Exception:
        return cv2.imread(path)

def main():
    print("Starting produce threshold calibration across research datasets...")
    rules_data = rule_engine.load_rules()
    foods_cfg = rules_data["foods"]
    
    # Path mappings to our real local datasets
    DS2_ROOT = os.path.abspath(os.path.join(BACKEND_DIR, "..", "research_data", "fruit_dataset", "Fruits Original"))
    DS1_FRESH = os.path.abspath(os.path.join(BACKEND_DIR, "..", "research_data", "freshness_dataset", "Dataset", "Fresh"))
    
    # Map rule engine food name -> directory paths with Fresh images
    fresh_sources = {
        "apple": [
            os.path.join(DS2_ROOT, "Apple", "Fresh"),
            os.path.join(DS1_FRESH, "FreshApple")
        ],
        "banana": [
            os.path.join(DS2_ROOT, "Banana", "Fresh"),
            os.path.join(DS1_FRESH, "FreshBanana")
        ],
        "grape": [
            os.path.join(DS2_ROOT, "Grape", "Fresh")
        ],
        "mango": [
            os.path.join(DS2_ROOT, "Mango", "Fresh"),
            os.path.join(DS1_FRESH, "FreshMango")
        ],
        "orange": [
            os.path.join(DS2_ROOT, "Orange", "Fresh"),
            os.path.join(DS1_FRESH, "FreshOrange")
        ],
        "tomato": [
            os.path.join(DS1_FRESH, "FreshTomato")
        ],
        "cucumber": [
            os.path.join(DS1_FRESH, "FreshCucumber")
        ],
        "carrot": [
            os.path.join(DS1_FRESH, "FreshCarrot")
        ],
        "potato": [
            os.path.join(DS1_FRESH, "FreshPotato")
        ],
        "strawberry": [
            os.path.join(DS1_FRESH, "FreshStrawberry")
        ],
        "bell_pepper": [
            os.path.join(DS1_FRESH, "FreshBellpepper")
        ],
        "capsicum": [
            os.path.join(DS1_FRESH, "FreshCapciscum")
        ],
        "bitter_gourd": [
            os.path.join(DS1_FRESH, "FreshBittergroud")
        ],
        "okra": [
            os.path.join(DS1_FRESH, "FreshOkara")
        ]
    }
    
    max_samples_per_crop = 60
    extracted_rows = []
    
    for food_name, dirs in fresh_sources.items():
        if food_name not in foods_cfg:
            continue
        per_obj = foods_cfg[food_name].get("per_object", False)
        
        # Collect candidate images
        all_imgs = []
        for d in dirs:
            if os.path.exists(d):
                all_imgs.extend(glob.glob(os.path.join(d, "*.jpg")) + glob.glob(os.path.join(d, "*.png")))
                
        if not all_imgs:
            print(f"[Warning] No images found for {food_name}")
            continue
            
        # Stratified sampling
        step = max(1, len(all_imgs) // max_samples_per_crop)
        sample_paths = all_imgs[::step][:max_samples_per_crop]
        print(f"Processing {food_name}: extracting features from {len(sample_paths)} fresh images...")
        
        count = 0
        t0 = time.time()
        for p in sample_paths:
            img = load_unicode_image(p)
            if img is None:
                continue
            f = rule_engine.extract_features(img, per_object=per_obj)
            if f is not None:
                f["food"] = food_name
                f["label"] = "Fresh"
                f["file"] = p
                extracted_rows.append(f)
                count += 1
        elapsed = time.time() - t0
        print(f"  -> Extracted {count} valid samples for {food_name} in {elapsed:.1f}s")
        
    df = pd.DataFrame(extracted_rows)
    features_csv = os.path.join(BACKEND_DIR, "app", "services", "calibrated_features.csv")
    df.to_csv(features_csv, index=False)
    print(f"Saved {len(df)} total feature rows to {features_csv}")
    
    # Now calibrate thresholds
    thresholds_json = os.path.join(BACKEND_DIR, "app", "services", "thresholds.json")
    thresholds = {}
    
    for food_name, cfg in foods_cfg.items():
        rules = cfg["rules"] + rules_data.get("global_rules", [])
        used_feats = {c["f"] for r in rules for c in r["all"]}
        
        sub = df[(df["food"] == food_name) & (df["label"] == "Fresh")]
        t = {}
        
        if len(sub) >= 15:
            # Calibrate from empirical data
            for feat in used_feats:
                if feat in sub.columns:
                    vals = sub[feat].dropna().values
                    if len(vals) > 0:
                        t[feat] = {
                            "warn": float(np.percentile(vals, rule_engine.SETTINGS["warn_pct"])),
                            "rot": float(np.percentile(vals, rule_engine.SETTINGS["rot_pct"]))
                        }
            t["_fresh_stats"] = {
                feat: {"mean": float(sub[feat].mean()), "std": float(sub[feat].std())}
                for feat in ("sat_mean", "sat_std", "gloss") if feat in sub.columns
            }
            print(f"Calibrated empirical thresholds for: {food_name} (from {len(sub)} samples)")
        else:
            # Fallback baseline thresholds for foods not present in primary vision dataset
            # (e.g. dried fruits, nuts, chile pepper)
            for feat in used_feats:
                if "patch" in feat or "mould" in feat:
                    t[feat] = {"warn": 0.08, "rot": 0.18}
                elif "spot_density" in feat:
                    t[feat] = {"warn": 15.0, "rot": 35.0}
                elif "wrinkle" in feat:
                    t[feat] = {"warn": 2.5, "rot": 4.5}
                elif "share" in feat:
                    t[feat] = {"warn": 0.12, "rot": 0.25}
                elif "shape" in feat:
                    t[feat] = {"warn": 0.15, "rot": 0.30}
                elif feat == "gas":
                    t[feat] = {"warn": 25.0, "rot": 60.0}
                else:
                    t[feat] = {"warn": 0.10, "rot": 0.20}
            t["_fresh_stats"] = {
                "sat_mean": {"mean": 100.0, "std": 25.0},
                "sat_std": {"mean": 30.0, "std": 10.0},
                "gloss": {"mean": 0.02, "std": 0.01}
            }
            print(f"Assigned structured baseline thresholds for: {food_name}")
            
        thresholds[food_name] = t
        
    with open(thresholds_json, "w") as fh:
        json.dump(thresholds, fh, indent=2)
        
    print(f"\nSuccessfully generated {thresholds_json} with calibrated rules for all {len(thresholds)} foods!")

if __name__ == "__main__":
    main()
