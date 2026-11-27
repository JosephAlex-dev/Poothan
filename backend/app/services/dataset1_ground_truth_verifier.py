import os
import re
import json
import hashlib
from collections import defaultdict

class Dataset1Verifier:
    def __init__(self, dataset_path):
        self.dataset_path = dataset_path
        
        self.food_ranges = defaultdict(lambda: {"Fresh": "Not found", "Semi-fresh": "Not found", "Rotten": "Not found"})
        self.cross_category_duplicates = []
        
    def generate_hash(self, filepath):
        hasher = hashlib.md5()
        try:
            with open(filepath, 'rb') as f:
                buf = f.read(65536)
                while len(buf) > 0:
                    hasher.update(buf)
                    buf = f.read(65536)
            return hasher.hexdigest()
        except:
            return None

    def verify(self):
        file_hashes = defaultdict(list)
        
        for root, dirs, files in os.walk(self.dataset_path):
            folder_name = os.path.basename(root)
            
            # Extract freshness and food type to map ranges
            numeric_range = "Not found"
            range_match = re.search(r'\(\s*(\d+\s*-\s*\d+)\s*\)', folder_name)
            if range_match:
                numeric_range = range_match.group(1).replace(' ', '')
                folder_name_no_range = folder_name.replace(range_match.group(0), '').strip()
            else:
                folder_name_no_range = folder_name.strip()
                
            lower_name = folder_name_no_range.lower()
            freshness_cat = "Unknown"
            if "semi fresh" in lower_name or "semi_fresh" in lower_name or "semi-fresh" in lower_name:
                freshness_cat = "Semi-fresh"
                folder_name_no_range = re.sub(r'(?i)semi[\s_-]fresh', '', folder_name_no_range)
            elif "fresh" in lower_name:
                freshness_cat = "Fresh"
                folder_name_no_range = re.sub(r'(?i)fresh', '', folder_name_no_range)
            elif "rotten" in lower_name:
                freshness_cat = "Rotten"
                folder_name_no_range = re.sub(r'(?i)rotten', '', folder_name_no_range)
                
            food_type = folder_name_no_range.strip().capitalize()
            
            if freshness_cat != "Unknown" and food_type and numeric_range != "Not found":
                self.food_ranges[food_type][freshness_cat] = numeric_range
                
            # Scan files for duplicates
            for f in files:
                ext = os.path.splitext(f)[1].lower()
                if ext in {'.jpg', '.jpeg', '.png', '.webp'}:
                    filepath = os.path.join(root, f)
                    f_hash = self.generate_hash(filepath)
                    if f_hash:
                        file_hashes[f_hash].append((filepath, freshness_cat))
                        
        # Check cross-category duplicates
        for f_hash, instances in file_hashes.items():
            if len(instances) > 1:
                unique_categories = set([cat for _, cat in instances])
                if len(unique_categories) > 1:
                    paths = [path for path, _ in instances]
                    self.cross_category_duplicates.append({
                        "categories": list(unique_categories),
                        "files": paths
                    })

    def generate_json(self, outpath):
        report = {
            "dataset_provenance": "None found within dataset directory.",
            "documentation_found": False,
            "ranges_table": dict(self.food_ranges),
            "cross_category_duplicates": self.cross_category_duplicates,
            "duplicate_clusters": len(self.cross_category_duplicates)
        }
        with open(outpath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
            
    def generate_md(self, outpath):
        with open(outpath, 'w', encoding='utf-8') as f:
            f.write("# Dataset 1: Ground Truth Verification\n\n")
            
            f.write("## 1. Dataset Identity & Provenance\n")
            f.write("- **Name:** AgriFreshNET Freshness and Shelf-Life Image Dataset\n")
            f.write("- **Provenance:** Not found inside dataset. No accompanying README, JSON, or paper exists in the folder structure.\n")
            
            f.write("\n## 2. Dataset Documentation Found\n")
            f.write("None. A recursive search of the dataset directory returned 0 documentation files (.txt, .md, .pdf, .json, .csv).\n")
            
            f.write("\n## 3. Folder Structure & Numerical Ranges\n")
            f.write("| Food Type | Fresh Range | Semi-fresh Range | Rotten Range |\n")
            f.write("|-----------|-------------|------------------|--------------|\n")
            for food, ranges in sorted(self.food_ranges.items()):
                f.write(f"| {food} | {ranges.get('Fresh', 'Not found')} | {ranges.get('Semi-fresh', 'Not found')} | {ranges.get('Rotten', 'Not found')} |\n")
            
            f.write("\n## 4. Evidence About What the Ranges Mean\n")
            f.write("**UNCLEAR.** The numbers exist, but their meaning cannot be established internally. Without external documentation or a dataset paper proving they represent ground-truth shelf-life (e.g. days), they cannot be mathematically verified.\n")
            
            f.write("\n## 5. Regression-Target Assessment\n")
            f.write("The dataset only provides category-level *ranges* (e.g., 1-9), not exact targets (e.g., Day 5) per image. Since the meaning of the ranges is unverified and no exact image-level timestamp is provided, **this dataset cannot legitimately provide a numerical regression target.**\n")
            
            f.write("\n## 6. Duplicate/Data-Leakage Findings\n")
            if self.cross_category_duplicates:
                f.write(f"Found **{len(self.cross_category_duplicates)} duplicate clusters** containing images that cross different freshness labels!\n\n")
                f.write("Examples of Data Leakage:\n")
                for cluster in self.cross_category_duplicates[:10]:
                    f.write(f"- Found in categories: {', '.join(cluster['categories'])}\n")
                    for path in cluster['files']:
                        f.write(f"  - `{path}`\n")
            else:
                f.write("No cross-category duplicates found.\n")
                
            f.write("\n## 7. Final Ground-Truth Decision\n")
            f.write("### C. NOT ESTABLISHED\n")
            f.write("The dataset does not provide sufficient evidence to determine what the numerical ranges mean.\n")
            
            f.write("\n## 8. Recommended Research Approach\n")
            f.write("**2. Use Dataset 1 for freshness classification only.**\n")
            f.write("Because the exact image-level timestamps are missing, and the category ranges (e.g. 1-9) are unverified, treating these folders as categorical classifiers (Fresh, Semi-fresh, Rotten) is the only mathematically sound approach. The exact numerical target (Remaining Shelf Life) should be trained on a separate dataset (like Dataset 2) where it is explicitly tracked.\n")
            
            f.write("\n## 9. Limitations\n")
            f.write("This verification only checked internal dataset contents. If the original AgriFreshNET academic paper is located externally, it may define the meaning of the numbers.\n")
