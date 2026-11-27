"""
Ingestion script: Extracts new dataset images into combined_food and combined_freshness.
Preserves existing dataset structure and classes.
"""

import os
import zipfile
import shutil
from pathlib import Path

BASE_DIR = Path(r"D:\Joseph s Files\Research\POOTHAN — See Freshness. Predict Shelf Life\research_data")
FOOD_DIR = BASE_DIR / "combined_food"
FRESH_DIR = BASE_DIR / "combined_freshness"

def ensure_dirs():
    FOOD_DIR.mkdir(parents=True, exist_ok=True)
    FRESH_DIR.mkdir(parents=True, exist_ok=True)
    for c in ["Fresh", "Rotten", "Adulterated"]:
        (FRESH_DIR / c).mkdir(exist_ok=True)

def ingest_fruit_and_vegetables():
    zip_path = BASE_DIR / "Fruit and Vegetable new dataset.zip"
    if not zip_path.exists():
        print(f"Skipping {zip_path.name} (not found)")
        return
    print(f"\n--- Ingesting {zip_path.name} ---")
    
    # Mapping of folder keywords to target food and freshness
    mapping = {
        "freshapple": ("Apple", "Fresh"),
        "rottenapple": ("Apple", "Rotten"),
        "freshbanana": ("Banana", "Fresh"),
        "rottenbanana": ("Banana", "Rotten"),
        "freshmango": ("Mango", "Fresh"),
        "rottenmango": ("Mango", "Rotten"),
        "freshorange": ("Orange", "Fresh"),
        "rottenorange": ("Orange", "Rotten"),
        "freshstrawberry": ("Strawberry", "Fresh"),
        "rottenstrawberry": ("Strawberry", "Rotten"),
        "freshbellpepper": ("BellPepper", "Fresh"),
        "rottenbellpepper": ("BellPepper", "Rotten"),
        "freshcarrot": ("Carrot", "Fresh"),
        "rottencarrot": ("Carrot", "Rotten"),
        "freshcucumber": ("Cucumber", "Fresh"),
        "rottencucumber": ("Cucumber", "Rotten"),
        "freshpotato": ("Potato", "Fresh"),
        "rottenpotato": ("Potato", "Rotten"),
        "freshtomato": ("Tomato", "Fresh"),
        "rottentomato": ("Tomato", "Rotten"),
    }
    
    counts_food = {}
    counts_fresh = {"Fresh": 0, "Rotten": 0}
    
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name_lower = member.filename.lower()
            if not name_lower.endswith(('.jpg', '.jpeg', '.png')):
                continue
            
            # Find match in mapping
            matched_food = None
            matched_fresh = None
            for key, (food, fresh) in mapping.items():
                if f"/{key}/" in name_lower or name_lower.startswith(f"{key}/"):
                    matched_food = food
                    matched_fresh = fresh
                    break
            
            if matched_food and matched_fresh:
                filename = "fv_" + Path(member.filename).name
                file_bytes = zf.read(member.filename)
                
                # Copy to combined_food
                target_food_dir = FOOD_DIR / matched_food
                target_food_dir.mkdir(exist_ok=True)
                (target_food_dir / filename).write_bytes(file_bytes)
                counts_food[matched_food] = counts_food.get(matched_food, 0) + 1
                
                # Copy to combined_freshness
                target_fresh_dir = FRESH_DIR / matched_fresh
                (target_fresh_dir / filename).write_bytes(file_bytes)
                counts_fresh[matched_fresh] += 1
                
    print(f"  Food items added: {counts_food}")
    print(f"  Freshness items added: {counts_fresh}")

def ingest_vegnet():
    zip_path = BASE_DIR / "VegNet (Unripe, Ripe, Old, Dried and Damaged).zip"
    if not zip_path.exists():
        print(f"Skipping {zip_path.name} (not found)")
        return
    print(f"\n--- Ingesting {zip_path.name} ---")
    
    counts_food = {}
    counts_fresh = {"Fresh": 0, "Rotten": 0}
    
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name_lower = member.filename.lower()
            if not name_lower.endswith(('.jpg', '.jpeg', '.png')):
                continue
            
            parts = member.filename.split('/')
            if len(parts) < 3:
                continue
            
            produce_part = parts[1].lower()
            stage_part = parts[2].lower()
            
            # Classify food
            if "bell pepper" in produce_part:
                food = "BellPepper"
            elif "tomato" in produce_part:
                food = "Tomato"
            elif "chile" in produce_part or "chili" in produce_part or "pepper" in produce_part:
                food = "ChilePepper"
            else:
                continue
                
            # Classify freshness
            fresh = None
            if "ripe" in stage_part and "unripe" not in stage_part:
                fresh = "Fresh"
            elif any(s in stage_part for s in ["damaged", "old", "dried"]):
                fresh = "Rotten"
            # note: 'unripe' can be added to food type without corrupting fresh vs rotten binary
            
            filename = "vegnet_" + Path(member.filename).name
            file_bytes = zf.read(member.filename)
            
            target_food_dir = FOOD_DIR / food
            target_food_dir.mkdir(exist_ok=True)
            (target_food_dir / filename).write_bytes(file_bytes)
            counts_food[food] = counts_food.get(food, 0) + 1
            
            if fresh:
                target_fresh_dir = FRESH_DIR / fresh
                (target_fresh_dir / filename).write_bytes(file_bytes)
                counts_fresh[fresh] += 1
                
    print(f"  Food items added: {counts_food}")
    print(f"  Freshness items added: {counts_fresh}")

def ingest_dry_fruits():
    zip_path = BASE_DIR / "Dry Fruit Image Dataset.zip"
    if not zip_path.exists():
        print(f"Skipping {zip_path.name} (not found)")
        return
    print(f"\n--- Ingesting {zip_path.name} ---")
    
    food_map = {
        "almond": "Almond",
        "cashew": "Cashew",
        "fig": "Fig",
        "raisin": "Raisin"
    }
    
    counts_food = {}
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name_lower = member.filename.lower()
            if not name_lower.endswith(('.jpg', '.jpeg', '.png')):
                continue
            
            matched_food = None
            for key, food_cls in food_map.items():
                if f"/{key}/" in name_lower:
                    matched_food = food_cls
                    break
            
            if matched_food:
                filename = "df_" + Path(member.filename).name
                file_bytes = zf.read(member.filename)
                
                target_food_dir = FOOD_DIR / matched_food
                target_food_dir.mkdir(exist_ok=True)
                (target_food_dir / filename).write_bytes(file_bytes)
                counts_food[matched_food] = counts_food.get(matched_food, 0) + 1
                
    print(f"  Food items added: {counts_food}")

def ingest_cocoa_beans():
    zip_path = BASE_DIR / "CocoaBeansQCV.zip"
    if not zip_path.exists():
        print(f"Skipping {zip_path.name} (not found)")
        return
    print(f"\n--- Ingesting {zip_path.name} ---")
    
    counts_food = 0
    counts_fresh = {"Fresh": 0, "Rotten": 0}
    
    # We use '1. Raw Extracted Cocoa Beans Image' and '8. Cropping Object Image'
    with zipfile.ZipFile(zip_path, 'r') as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            name = member.filename
            name_lower = name.lower()
            if not name_lower.endswith(('.jpg', '.jpeg', '.png')):
                continue
            
            # Select raw and cropped images
            if not ("1. raw extracted" in name_lower or "8. cropping object" in name_lower):
                continue
            
            fresh = None
            if "good quality" in name_lower:
                fresh = "Fresh"
            elif "poor quality" in name_lower:
                fresh = "Rotten"
                
            prefix = "cb_raw_" if "1. raw" in name_lower else "cb_crop_"
            filename = prefix + Path(member.filename).name
            file_bytes = zf.read(member.filename)
            
            target_food_dir = FOOD_DIR / "CocoaBean"
            target_food_dir.mkdir(exist_ok=True)
            (target_food_dir / filename).write_bytes(file_bytes)
            counts_food += 1
            
            if fresh:
                target_fresh_dir = FRESH_DIR / fresh
                (target_fresh_dir / filename).write_bytes(file_bytes)
                counts_fresh[fresh] += 1
                
    print(f"  CocoaBean items added to Food Detector: {counts_food}")
    print(f"  CocoaBean items added to Freshness: {counts_fresh}")

if __name__ == "__main__":
    ensure_dirs()
    ingest_fruit_and_vegetables()
    ingest_vegnet()
    ingest_dry_fruits()
    ingest_cocoa_beans()
    print("\nIngestion complete!")
