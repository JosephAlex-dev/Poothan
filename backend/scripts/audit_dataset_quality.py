"""
POOTHAN Offline Dataset Quality Auditor & Cleaner
Scans research_data/combined_food or research_data/combined_freshness to detect:
1. Severely blurry images (Laplacian variance < threshold)
2. Pitch-black / under-exposed images (mean brightness < threshold)
3. Completely washed-out / over-exposed images (mean brightness > threshold)
4. Corrupted / unreadable image headers
"""

import os
import argparse
from pathlib import Path
from PIL import Image
import cv2
import numpy as np

def audit_directory(target_dir: Path, blur_thresh: float = 15.0, dark_thresh: float = 15.0, bright_thresh: float = 245.0):
    print(f"\n=======================================================")
    print(f"Auditing Dataset Directory: {target_dir}")
    print(f"Blur Threshold: {blur_thresh} | Dark: {dark_thresh} | Bright: {bright_thresh}")
    print(f"=======================================================")
    
    total_scanned = 0
    issues = {
        "corrupted": [],
        "blurry": [],
        "too_dark": [],
        "too_bright": []
    }

    extensions = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    for root, _, files in os.walk(target_dir):
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext not in extensions:
                continue
            
            total_scanned += 1
            f_path = os.path.join(root, f)
            
            try:
                # Read image
                img_bgr = cv2.imread(f_path)
                if img_bgr is None:
                    issues["corrupted"].append(f_path)
                    continue
                
                # Check illumination
                gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
                mean_bright = float(np.mean(gray))
                if mean_bright < dark_thresh:
                    issues["too_dark"].append(f_path)
                    continue
                elif mean_bright > bright_thresh:
                    issues["too_bright"].append(f_path)
                    continue
                
                # Check blurriness via Laplacian variance
                lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                if lap_var < blur_thresh:
                    issues["blurry"].append(f_path)
                    
            except Exception as e:
                issues["corrupted"].append(f_path)
                
            if total_scanned % 5000 == 0:
                print(f"  Scanned {total_scanned:,} images...")

    print(f"\nAudit Finished for {target_dir.name}!")
    print(f"  Total Scanned: {total_scanned:,}")
    print(f"  Corrupted / Unreadable: {len(issues['corrupted']):,}")
    print(f"  Severely Blurry (<{blur_thresh}): {len(issues['blurry']):,}")
    print(f"  Pitch Dark (<{dark_thresh}): {len(issues['too_dark']):,}")
    print(f"  Overexposed (>{bright_thresh}): {len(issues['too_bright']):,}")
    
    total_defects = sum(len(v) for v in issues.values())
    health_pct = 100.0 * (1.0 - (total_defects / max(1, total_scanned)))
    print(f"  Dataset Health Score: {health_pct:.2f}%\n")
    return issues

if __name__ == "__main__":
    base = Path(r"D:\Joseph s Files\Research\POOTHAN — See Freshness. Predict Shelf Life\research_data")
    food_dir = base / "combined_food"
    if food_dir.exists():
        audit_directory(food_dir)
