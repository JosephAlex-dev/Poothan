import os
import hashlib
from collections import defaultdict
from PIL import Image
import json
import re

class DatasetInspector:
    def __init__(self, dataset_path):
        self.dataset_path = dataset_path
        self.valid_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
        
        # Image stats
        self.total_files = 0
        self.total_images = 0
        self.valid_images = 0
        self.corrupt_images = 0
        
        self.extensions = defaultdict(int)
        self.image_dimensions = defaultdict(int)
        self.color_modes = defaultdict(int)
        
        self.min_width = float('inf')
        self.min_height = float('inf')
        self.max_width = 0
        self.max_height = 0
        
        # Folder info
        self.folders_info = []
        
        # Categories
        self.freshness_categories = defaultdict(int)
        self.food_types = defaultdict(int)
        self.food_type_freshness = defaultdict(lambda: defaultdict(int))
        self.numeric_ranges = defaultdict(int)
        self.exact_folders = defaultdict(int)
        
        self.corrupt_files_list = []
        self.duplicates = []
        
        self.file_hashes = defaultdict(list)

    def generate_hash(self, filepath):
        hasher = hashlib.md5()
        try:
            with open(filepath, 'rb') as f:
                buf = f.read(65536)
                while len(buf) > 0:
                    hasher.update(buf)
                    buf = f.read(65536)
            return hasher.hexdigest()
        except Exception:
            return None

    def parse_folder_name(self, folder_name, image_count):
        original_name = folder_name
        self.exact_folders[original_name] += image_count
        
        # Extract numeric range e.g. "(1-4)" or "( 3-5)"
        numeric_range = None
        range_match = re.search(r'\(\s*(\d+\s*-\s*\d+)\s*\)', folder_name)
        if range_match:
            numeric_range = range_match.group(1).replace(' ', '')
            self.numeric_ranges[numeric_range] += image_count
            folder_name = folder_name.replace(range_match.group(0), '').strip()
        
        # Extract Freshness Category
        freshness_cat = "Unknown"
        lower_name = folder_name.lower()
        if "semi fresh" in lower_name or "semi_fresh" in lower_name or "semi-fresh" in lower_name:
            freshness_cat = "Semi-fresh"
            folder_name = re.sub(r'(?i)semi[\s_-]fresh', '', folder_name)
        elif "fresh" in lower_name:
            freshness_cat = "Fresh"
            folder_name = re.sub(r'(?i)fresh', '', folder_name)
        elif "rotten" in lower_name:
            freshness_cat = "Rotten"
            folder_name = re.sub(r'(?i)rotten', '', folder_name)
            
        self.freshness_categories[freshness_cat] += image_count
        
        # Remaining should be food type
        food_type = folder_name.strip()
        if not food_type:
            food_type = "Unknown"
        else:
            food_type = food_type.capitalize()
            
        self.food_types[food_type] += image_count
        self.food_type_freshness[food_type][freshness_cat] += image_count
        
        return {
            "original_name": original_name,
            "freshness": freshness_cat,
            "food_type": food_type,
            "numeric_range": numeric_range
        }

    def inspect(self):
        for root, dirs, files in os.walk(self.dataset_path):
            folder_name = os.path.basename(root)
            # Ignore hidden folders
            if folder_name.startswith('.') or folder_name.startswith('__'):
                continue
                
            folder_image_count = 0
            folder_extensions = defaultdict(int)
            
            for file in files:
                # Ignore hidden and non-image files
                if file.startswith('.'):
                    continue
                    
                self.total_files += 1
                ext = os.path.splitext(file)[1].lower()
                
                if ext in self.valid_extensions:
                    self.total_images += 1
                    folder_image_count += 1
                    self.extensions[ext] += 1
                    folder_extensions[ext] += 1
                    
                    file_path = os.path.join(root, file)
                    
                    # Duplicate check
                    f_hash = self.generate_hash(file_path)
                    if f_hash:
                        self.file_hashes[f_hash].append(file_path)
                    
                    # Image quality check
                    try:
                        with Image.open(file_path) as img:
                            img.verify() # verify it's a valid image
                        # Re-open to get properties since verify() can close/alter state
                        with Image.open(file_path) as img:
                            w, h = img.size
                            mode = img.mode
                            
                            self.valid_images += 1
                            dim_str = f"{w}x{h}"
                            self.image_dimensions[dim_str] += 1
                            self.color_modes[mode] += 1
                            
                            if w < self.min_width: self.min_width = w
                            if h < self.min_height: self.min_height = h
                            if w > self.max_width: self.max_width = w
                            if h > self.max_height: self.max_height = h
                            
                    except Exception as e:
                        self.corrupt_images += 1
                        self.corrupt_files_list.append({
                            "file": file_path,
                            "error": str(e)
                        })

            if folder_image_count > 0:
                parent_folder = os.path.basename(os.path.dirname(root))
                parsed_info = self.parse_folder_name(folder_name, folder_image_count)
                
                self.folders_info.append({
                    "path": root,
                    "folder_name": folder_name,
                    "parent_folder": parent_folder,
                    "image_count": folder_image_count,
                    "extensions": dict(folder_extensions),
                    "parsed_info": parsed_info
                })
                
        # Process duplicates
        for h, paths in self.file_hashes.items():
            if len(paths) > 1:
                self.duplicates.append(paths)

    def generate_json_report(self, filepath):
        report = {
            "dataset_path": self.dataset_path,
            "summary": {
                "total_files_scanned": self.total_files,
                "total_images": self.total_images,
                "valid_images": self.valid_images,
                "corrupt_images": self.corrupt_images,
                "duplicates_found": sum(len(paths)-1 for paths in self.duplicates)
            },
            "extensions": dict(self.extensions),
            "dimensions": {
                "min_width": self.min_width if self.min_width != float('inf') else 0,
                "min_height": self.min_height if self.min_height != float('inf') else 0,
                "max_width": self.max_width,
                "max_height": self.max_height,
                "common_dimensions": dict(sorted(self.image_dimensions.items(), key=lambda x: x[1], reverse=True)[:10])
            },
            "color_modes": dict(self.color_modes),
            "distributions": {
                "freshness_categories": dict(self.freshness_categories),
                "food_types": dict(self.food_types),
                "numeric_ranges": dict(self.numeric_ranges),
                "exact_folders": dict(self.exact_folders)
            },
            "food_type_by_freshness": {k: dict(v) for k, v in self.food_type_freshness.items()},
            "folders": self.folders_info,
            "corrupt_files": self.corrupt_files_list,
            "duplicates": self.duplicates
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
            
    def generate_md_report(self, filepath):
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("# Dataset 1: AgriFreshNET Freshness and Shelf-Life Image Dataset\n\n")
            
            f.write("## 1. Dataset Overview\n")
            f.write(f"- **Dataset Path:** `{self.dataset_path}`\n")
            f.write(f"- **Total Files Scanned:** {self.total_files}\n")
            f.write(f"- **Total Images Found:** {self.total_images}\n")
            f.write(f"- **Valid Images:** {self.valid_images}\n")
            f.write(f"- **Corrupt Images:** {self.corrupt_images}\n")
            dupes_count = sum(len(p)-1 for p in self.duplicates)
            f.write(f"- **Duplicate Files Found:** {dupes_count}\n\n")
            
            f.write("## 2. File Information\n")
            f.write("**Extensions:**\n")
            for ext, count in self.extensions.items():
                f.write(f"- `{ext}`: {count}\n")
            f.write("\n**Color Modes:**\n")
            for mode, count in self.color_modes.items():
                f.write(f"- `{mode}`: {count}\n")
                
            f.write("\n## 3. Image Dimensions\n")
            min_w = self.min_width if self.min_width != float('inf') else 0
            min_h = self.min_height if self.min_height != float('inf') else 0
            f.write(f"- **Minimum:** {min_w} x {min_h}\n")
            f.write(f"- **Maximum:** {self.max_width} x {self.max_height}\n")
            f.write("- **Most Common Dimensions:**\n")
            for dim, count in sorted(self.image_dimensions.items(), key=lambda x: x[1], reverse=True)[:10]:
                f.write(f"  - `{dim}`: {count} images\n")
            f.write("\n")
            
            f.write("## 4. Distributions\n")
            
            f.write("### A. Freshness Category\n")
            for cat, count in self.freshness_categories.items():
                pct = (count / self.total_images * 100) if self.total_images else 0
                f.write(f"- **{cat}:** {count} ({pct:.1f}%)\n")
                
            f.write("\n### B. Food Type\n")
            for food, count in self.food_types.items():
                f.write(f"- **{food}:** {count}\n")
                
            f.write("\n### C. Food Type + Freshness Category\n")
            for food, fresh_dict in self.food_type_freshness.items():
                f.write(f"**{food}**\n")
                for cat, count in fresh_dict.items():
                    f.write(f"- {cat}: {count}\n")
            f.write("\n")
            
            f.write("### D. Exact Folders\n")
            for name, count in sorted(self.exact_folders.items(), key=lambda x: x[1], reverse=True):
                f.write(f"- `{name}`: {count}\n")
            f.write("\n")
            
            f.write("## 5. Numeric Folder/Range Information\n")
            f.write("The following numeric ranges were extracted from folder names:\n")
            for rng, count in self.numeric_ranges.items():
                f.write(f"- `{rng}`: {count} images\n")
            f.write("\n")
            
            f.write("## 6. Folder Structure Details\n")
            f.write("| Folder Name | Image Count | Parent Folder | Parsed Freshness | Parsed Food | Parsed Range |\n")
            f.write("|-------------|-------------|---------------|------------------|-------------|--------------|\n")
            for folder in self.folders_info:
                p = folder['parsed_info']
                rng = p['numeric_range'] or "N/A"
                f.write(f"| {folder['folder_name']} | {folder['image_count']} | {folder['parent_folder']} | {p['freshness']} | {p['food_type']} | {rng} |\n")
            f.write("\n")
            
            if self.corrupt_files_list:
                f.write("## 7. Corrupt Files\n")
                for c in self.corrupt_files_list:
                    f.write(f"- `{c['file']}`: {c['error']}\n")
                f.write("\n")
                
            if self.duplicates:
                f.write("## 8. Duplicate Files\n")
                f.write("Groups of identical files based on MD5 hash:\n")
                for i, group in enumerate(self.duplicates[:10]): # Limit to 10 groups for brevity in MD
                    f.write(f"- **Group {i+1}:**\n")
                    for path in group:
                        f.write(f"  - `{path}`\n")
                if len(self.duplicates) > 10:
                    f.write(f"- *(And {len(self.duplicates) - 10} more duplicate groups... see JSON report for full list)*\n")
                f.write("\n")
                
            f.write("## 9. Observations & Unknowns\n")
            f.write("- **Dataset Balance:** Check the distribution tables above to see if classes are balanced.\n")
            f.write("- **Image Consistency:** Check if image dimensions and formats are standardized.\n")
            f.write("\n")
            
            f.write("## 10. Critical Research Rule: Ground Truth Interpretation\n")
            f.write("> **The numerical folder/range information was observed from the dataset structure, but its semantic meaning has not been established from the dataset contents alone.**\n\n")
            f.write("Based on the inspection:\n")
            
            has_freshness = len(self.freshness_categories) > 0 and "Unknown" not in self.freshness_categories or self.freshness_categories["Unknown"] < self.total_images
            has_food = len(self.food_types) > 0 and "Unknown" not in self.food_types or self.food_types["Unknown"] < self.total_images
            
            f.write(f"- **Freshness classification labels:** {'Observed from folder names' if has_freshness else 'Not found'}\n")
            f.write(f"- **Food-type labels:** {'Observed from folder names' if has_food else 'Not found'}\n")
            f.write("- **Explicit remaining-shelf-life labels:** Not found. (Numeric ranges exist but their meaning is unverified).\n")
            f.write("- **Other identifiable targets:** None explicitly defined in structure.\n")
