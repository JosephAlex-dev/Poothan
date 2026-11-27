import os
import sys
import re
import json
import hashlib
import shutil
import random
from collections import defaultdict
from PIL import Image
import csv

def generate_hash(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            buf = f.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = f.read(65536)
        return hasher.hexdigest()
    except Exception as e:
        print(f"Error hashing {filepath}: {e}")
        return None

def main():
    original_dataset_dir = r"D:\Joseph s Files\Research\Processed Data\Processed Data"
    clean_dataset_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "dataset1_clean")
    reports_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dataset_reports")
    
    if os.path.exists(clean_dataset_dir) and len(os.listdir(clean_dataset_dir)) > 0:
        print(f"Error: Output directory {clean_dataset_dir} already exists and is not empty.")
        print("Stopping to prevent silent overwrite.")
        sys.exit(1)

    os.makedirs(clean_dataset_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    print("Phase 1: Discovery & Hashing...")
    file_registry = []
    hash_groups = defaultdict(list)
    
    total_original_files = 0
    food_counts = defaultdict(int)
    freshness_counts = defaultdict(int)

    for root, dirs, files in os.walk(original_dataset_dir):
        folder_name = os.path.basename(root)
        
        # Parse logic
        range_match = re.search(r'\(\s*(\d+\s*-\s*\d+)\s*\)', folder_name)
        if range_match:
            folder_name_no_range = folder_name.replace(range_match.group(0), '').strip()
        else:
            folder_name_no_range = folder_name.strip()
            
        lower_name = folder_name_no_range.lower()
        freshness_label = "unknown"
        if "semi fresh" in lower_name or "semi_fresh" in lower_name or "semi-fresh" in lower_name:
            freshness_label = "semi_fresh"
            folder_name_no_range = re.sub(r'(?i)semi[\s_-]fresh', '', folder_name_no_range)
        elif "fresh" in lower_name:
            freshness_label = "fresh"
            folder_name_no_range = re.sub(r'(?i)fresh', '', folder_name_no_range)
        elif "rotten" in lower_name:
            freshness_label = "rotten"
            folder_name_no_range = re.sub(r'(?i)rotten', '', folder_name_no_range)
            
        food_type = folder_name_no_range.strip().lower()
        if not food_type or freshness_label == "unknown":
            continue

        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext in {'.jpg', '.jpeg', '.png', '.webp'}:
                total_original_files += 1
                filepath = os.path.join(root, f)
                f_hash = generate_hash(filepath)
                
                record = {
                    "original_path": filepath,
                    "food_type": food_type,
                    "freshness_label": freshness_label,
                    "hash": f_hash,
                    "filename": f
                }
                file_registry.append(record)
                hash_groups[f_hash].append(record)
                
                food_counts[food_type] += 1
                freshness_counts[freshness_label] += 1

    print("Phase 2: Duplicate Resolution...")
    clean_groups = []
    excluded_files = []
    cross_category_duplicate_groups = 0
    duplicate_groups_count = 0

    for f_hash, records in hash_groups.items():
        if len(records) > 1:
            duplicate_groups_count += 1
            unique_freshness = set([r['freshness_label'] for r in records])
            if len(unique_freshness) > 1:
                # Contradictory!
                cross_category_duplicate_groups += 1
                for r in records:
                    r['exclusion_reason'] = "Exact duplicate exists under conflicting freshness labels"
                    excluded_files.append(r)
                continue
        # If safe, add the group
        clean_groups.append({"hash": f_hash, "records": records, "food": records[0]['food_type'], "freshness": records[0]['freshness_label']})

    print("Phase 3: Splitting...")
    # Group by stratum: (food, freshness)
    strata = defaultdict(list)
    for grp in clean_groups:
        strata[(grp['food'], grp['freshness'])].append(grp)

    random.seed(42)
    splits = {"train": [], "validation": [], "test": []}
    
    for stratum_key, groups in strata.items():
        # Sort hashes for reproducibility before shuffle
        groups.sort(key=lambda x: x['hash'])
        random.shuffle(groups)
        
        n = len(groups)
        n_train = int(n * 0.70)
        n_val = int(n * 0.15)
        
        train_grps = groups[:n_train]
        val_grps = groups[n_train:n_train+n_val]
        test_grps = groups[n_train+n_val:]
        
        for g in train_grps:
            for r in g['records']: r['split'] = 'train'; splits['train'].append(r)
        for g in val_grps:
            for r in g['records']: r['split'] = 'validation'; splits['validation'].append(r)
        for g in test_grps:
            for r in g['records']: r['split'] = 'test'; splits['test'].append(r)

    print("Phase 4: Output Generation & Image Integrity...")
    manifest = []
    
    final_stats = {
        "train": 0, "validation": 0, "test": 0,
        "fresh": 0, "semi_fresh": 0, "rotten": 0,
        "food_distribution": defaultdict(int),
        "food_x_freshness": defaultdict(lambda: defaultdict(int))
    }

    for split_name, records in splits.items():
        for r in records:
            freshness = r['freshness_label']
            food = r['food_type']
            
            # Create dest folder
            dest_folder = os.path.join(clean_dataset_dir, split_name, freshness)
            os.makedirs(dest_folder, exist_ok=True)
            
            # Create unique filename
            unique_filename = f"{food}_{r['hash'][:8]}_{r['filename']}"
            dest_path = os.path.join(dest_folder, unique_filename)
            
            # Copy file
            shutil.copy2(r['original_path'], dest_path)
            
            # Integrity check
            try:
                with Image.open(dest_path) as img:
                    img.verify()
                # Reopen to get details (verify closes it)
                with Image.open(dest_path) as img:
                    width, height = img.size
                    mode = img.mode
            except Exception as e:
                print(f"Image integrity failed for {dest_path}: {e}")
                width, height, mode = 0, 0, "ERROR"

            # Update stats
            final_stats[split_name] += 1
            final_stats[freshness] += 1
            final_stats["food_distribution"][food] += 1
            final_stats["food_x_freshness"][food][freshness] += 1
            
            manifest.append({
                "image_path": os.path.relpath(dest_path, clean_dataset_dir),
                "original_path": r['original_path'],
                "food_type": food,
                "freshness_label": freshness,
                "split": split_name,
                "image_width": width,
                "image_height": height,
                "image_mode": mode,
                "file_hash": r['hash']
            })

    print("Phase 5: Writing Metadata & Reports...")
    csv_path = os.path.join(clean_dataset_dir, "metadata.csv")
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=manifest[0].keys())
        writer.writeheader()
        writer.writerows(manifest)

    # Compile JSON report
    report_json = {
        "original_dataset_size": total_original_files,
        "duplicate_analysis": {
            "duplicate_groups_found": duplicate_groups_count,
            "cross_category_duplicate_groups": cross_category_duplicate_groups,
            "images_excluded": len(excluded_files)
        },
        "final_clean_dataset_size": len(manifest),
        "splits": {
            "train": final_stats["train"],
            "validation": final_stats["validation"],
            "test": final_stats["test"]
        },
        "class_distribution": {
            "fresh": final_stats["fresh"],
            "semi_fresh": final_stats["semi_fresh"],
            "rotten": final_stats["rotten"]
        },
        "food_distribution": dict(final_stats["food_distribution"]),
        "food_x_freshness_distribution": {k: dict(v) for k, v in final_stats["food_x_freshness"].items()}
    }

    json_path = os.path.join(reports_dir, "dataset1_cleaning_report.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(report_json, f, indent=2)

    md_path = os.path.join(reports_dir, "dataset1_cleaning_report.md")
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("# Dataset 1 Cleaning & Preparation Report\n\n")
        f.write("## 1. Original Dataset Overview\n")
        f.write(f"- **Total Original Images:** {total_original_files}\n")
        
        f.write("\n## 2. Duplicate Analysis & Exclusions\n")
        f.write(f"- **Duplicate Groups Found:** {duplicate_groups_count}\n")
        f.write(f"- **Cross-Category (Contradictory) Groups:** {cross_category_duplicate_groups}\n")
        f.write(f"- **Images Excluded:** {len(excluded_files)} (Reason: Exact duplicate exists under conflicting freshness labels)\n")
        
        f.write("\n## 3. Clean Dataset Statistics\n")
        f.write(f"- **Final Usable Images:** {len(manifest)}\n")
        f.write(f"### Splits (70/15/15 Target, Group-Aware)\n")
        f.write(f"- Train: {final_stats['train']}\n")
        f.write(f"- Validation: {final_stats['validation']}\n")
        f.write(f"- Test: {final_stats['test']}\n")
        
        f.write("\n### Class Distribution\n")
        f.write(f"- Fresh: {final_stats['fresh']}\n")
        f.write(f"- Semi-fresh: {final_stats['semi_fresh']}\n")
        f.write(f"- Rotten: {final_stats['rotten']}\n")
        
        f.write("\n### Data Leakage Prevention\n")
        f.write("- **Methodology:** Image grouping by MD5 hash prior to random shuffle and split. No duplicate hash group spans multiple splits. Conflicting labels strictly excluded.\n")
        f.write("- **Random Seed:** 42\n")
        
        f.write("\n## 4. Output Locations\n")
        f.write(f"- **Metadata Manifest:** `{csv_path}`\n")
        f.write(f"- **Clean Images:** `{clean_dataset_dir}`\n")

    print("\n--- Preparation Complete ---")
    print(f"Original Count: {total_original_files}")
    print(f"Excluded Count: {len(excluded_files)}")
    print(f"Clean Count: {len(manifest)}")
    print(f"Train: {final_stats['train']}, Val: {final_stats['validation']}, Test: {final_stats['test']}")
    print(f"JSON: {json_path}")
    print(f"MD: {md_path}")
    print(f"Metadata: {csv_path}")
    print("ALL DONE")

if __name__ == "__main__":
    main()
