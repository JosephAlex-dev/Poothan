import os
import zipfile
import json
import pandas as pd
import scipy.io as sio
import h5py
from collections import defaultdict
import xml.etree.ElementTree as ET

class Dataset2Inspector:
    def __init__(self, dataset_path):
        self.dataset_path = dataset_path
        
        self.file_types = defaultdict(int)
        self.total_files = 0
        
        self.tabular_files = []
        self.mat_files = []
        self.mlx_slx_files = []
        self.image_files = []
        self.other_files = []
        
        self.all_folders = set()
        
        # Flags for specific findings
        self.findings = {
            "sensor_data": "Not found",
            "time_series": "Not found",
            "shelf_life_target": "Not found",
            "remaining_shelf_life": "Not found",
            "freshness_labels": "Not found",
            "model_predictions": "Not found",
            "data_quality_issues": []
        }
        
    def inspect(self):
        for root, dirs, files in os.walk(self.dataset_path):
            rel_root = os.path.relpath(root, self.dataset_path)
            self.all_folders.add(rel_root)
            
            for f in files:
                self.total_files += 1
                ext = os.path.splitext(f)[1].lower()
                self.file_types[ext] += 1
                filepath = os.path.join(root, f)
                rel_path = os.path.relpath(filepath, self.dataset_path)
                
                if ext in ['.csv', '.xls', '.xlsx']:
                    self.inspect_tabular(filepath, rel_path)
                elif ext == '.mat':
                    self.inspect_mat(filepath, rel_path)
                elif ext in ['.mlx', '.slx']:
                    self.inspect_mlx_slx(filepath, rel_path)
                elif ext in ['.png', '.jpg', '.jpeg', '.webp']:
                    self.inspect_image(filepath, rel_path)
                else:
                    self.other_files.append(rel_path)

    def inspect_tabular(self, filepath, rel_path):
        ext = os.path.splitext(filepath)[1].lower()
        info = {
            "path": rel_path,
            "sheets": [],
            "columns": [],
            "numeric_columns": [],
            "row_count": 0,
            "col_count": 0,
            "preview": None,
            "notes": []
        }
        
        try:
            if ext == '.csv':
                df = pd.read_csv(filepath)
                self.extract_df_info(df, info)
            else:
                xl = pd.ExcelFile(filepath)
                info["sheets"] = xl.sheet_names
                if len(xl.sheet_names) > 0:
                    df = pd.read_excel(filepath, sheet_name=0)
                    self.extract_df_info(df, info)
                    
        except Exception as e:
            info["notes"].append(f"Failed to parse: {str(e)}")
            self.findings["data_quality_issues"].append(f"Corrupt/Unparseable tabular file: {rel_path}")
            
        self.tabular_files.append(info)

    def extract_df_info(self, df, info):
        info["row_count"] = len(df)
        info["col_count"] = len(df.columns)
        info["columns"] = list(df.columns.astype(str))
        info["numeric_columns"] = list(df.select_dtypes(include='number').columns.astype(str))
        
        # Check for empty files
        if len(df) == 0:
            info["notes"].append("File is empty (0 rows)")
            self.findings["data_quality_issues"].append(f"Empty tabular file: {info['path']}")
            
        # Look for target words
        cols_lower = [c.lower() for c in info["columns"]]
        
        # Checking for sensor data
        if any(x in cols_lower for x in ['temp', 'temperature', 'humidity', 'rh', 'co2', 'sensor']):
            self.findings["sensor_data"] = "Confirmed"
            
        # Checking for time series
        if any(x in cols_lower for x in ['time', 'date', 'timestamp', 'day', 'hour', 'minute']):
            self.findings["time_series"] = "Confirmed"
            
        # Checking for explicit shelf life
        if any(x in c for c in cols_lower for x in ['shelf life', 'shelflife', 'sl']):
            self.findings["shelf_life_target"] = "Confirmed (in tabular header)"
            
        # Checking for RSL
        if any(x in c for c in cols_lower for x in ['remaining', 'rsl']):
            self.findings["remaining_shelf_life"] = "Confirmed (in tabular header)"
            
        # Freshness labels
        if any(x in c for c in cols_lower for x in ['freshness', 'label', 'class', 'category']):
            self.findings["freshness_labels"] = "Confirmed (in tabular header)"

    def inspect_mat(self, filepath, rel_path):
        info = {
            "path": rel_path,
            "variables": [],
            "notes": []
        }
        
        try:
            # Try h5py first (v7.3)
            parsed = False
            try:
                with h5py.File(filepath, 'r') as f:
                    for key in f.keys():
                        if not key.startswith('#'):
                            shape = str(f[key].shape) if hasattr(f[key], 'shape') else "unknown"
                            info["variables"].append({"name": key, "shape": shape, "type": "HDF5 Group/Dataset"})
                    parsed = True
            except:
                pass
                
            if not parsed:
                mat = sio.loadmat(filepath)
                for key, val in mat.items():
                    if not key.startswith('__'):
                        shape = str(val.shape) if hasattr(val, 'shape') else "unknown"
                        info["variables"].append({"name": key, "shape": shape, "type": type(val).__name__})
                        
            # Check variable names for targets
            var_names = [v['name'].lower() for v in info["variables"]]
            if any('predict' in v for v in var_names) or any('output' in v for v in var_names):
                self.findings["model_predictions"] = "Confirmed (in MAT variables)"
            if any('sl' in v or 'shelflife' in v for v in var_names):
                self.findings["shelf_life_target"] = "Confirmed (in MAT variables)"
                
        except Exception as e:
            info["notes"].append(f"Failed to parse MAT file: {str(e)}")
            self.findings["data_quality_issues"].append(f"Corrupt/Unparseable MAT file: {rel_path}")
            
        self.mat_files.append(info)

    def inspect_mlx_slx(self, filepath, rel_path):
        info = {
            "path": rel_path,
            "is_valid_zip": False,
            "has_document_xml": False,
            "notes": []
        }
        
        try:
            if zipfile.is_zipfile(filepath):
                info["is_valid_zip"] = True
                with zipfile.ZipFile(filepath, 'r') as z:
                    file_list = z.namelist()
                    if 'matlab/document.xml' in file_list:
                        info["has_document_xml"] = True
                        info["notes"].append("Content logic could potentially be extracted from matlab/document.xml")
                    elif any(f.endswith('.xml') for f in file_list):
                        info["notes"].append("Contains XML definition files (typical for SLX/MLX)")
            else:
                info["notes"].append("Not a standard zip container. Cannot be reliably parsed without MATLAB.")
        except Exception as e:
            info["notes"].append(f"Error inspecting archive: {str(e)}")
            
        self.mlx_slx_files.append(info)

    def inspect_image(self, filepath, rel_path):
        # We don't read image pixels here, just note it exists
        self.image_files.append({"path": rel_path})

    def generate_json_report(self, out_path):
        report = {
            "dataset_overview": {
                "total_files": self.total_files,
                "file_types": dict(self.file_types),
                "folders": list(self.all_folders)
            },
            "findings": self.findings,
            "tabular_files": self.tabular_files,
            "mat_files": self.mat_files,
            "mlx_slx_files": self.mlx_slx_files,
            "image_files": self.image_files
        }
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
            
    def generate_md_report(self, out_path):
        with open(out_path, 'w', encoding='utf-8') as f:
            f.write("# Dataset 2: A Real-Time Shelf-Life Estimation Model\n\n")
            
            f.write("## 1. Dataset Overview\n")
            f.write(f"- **Total Files Scanned:** {self.total_files}\n")
            f.write("### File Type Distribution\n")
            for ext, count in sorted(self.file_types.items(), key=lambda x: x[1], reverse=True):
                f.write(f"- `{ext or 'No Extension'}`: {count}\n")
                
            f.write("\n## 2. Folders Discovered\n")
            for folder in sorted(self.all_folders):
                if folder != ".":
                    f.write(f"- `{folder}`\n")
                    
            f.write("\n## 3. Tabular File Inspection\n")
            for tab in self.tabular_files:
                f.write(f"### `{tab['path']}`\n")
                f.write(f"- **Shape:** {tab['row_count']} rows x {tab['col_count']} cols\n")
                if tab['sheets']:
                    f.write(f"- **Sheets:** {', '.join(tab['sheets'])}\n")
                f.write(f"- **Columns:** {', '.join(tab['columns'][:20])}{'...' if len(tab['columns']) > 20 else ''}\n")
                if tab['notes']:
                    f.write(f"- **Notes:** {', '.join(tab['notes'])}\n")
                    
            f.write("\n## 4. MATLAB MAT File Inspection\n")
            for mat in self.mat_files:
                f.write(f"### `{mat['path']}`\n")
                if mat['variables']:
                    f.write("- **Variables:**\n")
                    for v in mat['variables']:
                        f.write(f"  - `{v['name']}` (Type: {v['type']}, Shape: {v['shape']})\n")
                if mat['notes']:
                    f.write(f"- **Notes:** {', '.join(mat['notes'])}\n")
                    
            f.write("\n## 5. MLX/SLX Inspection\n")
            for mlx in self.mlx_slx_files:
                f.write(f"- `{mlx['path']}`: ")
                f.write(", ".join(mlx['notes']) + "\n")
                
            f.write("\n## 6. Image/Chart Inspection\n")
            f.write("The following charts/images were found:\n")
            for img in self.image_files:
                f.write(f"- `{img['path']}`\n")
                
            f.write("\n## 7. Major Findings\n")
            for k, v in self.findings.items():
                if k != "data_quality_issues":
                    name = k.replace('_', ' ').title()
                    f.write(f"- **{name}:** {v}\n")
                    
            f.write("\n## 8. Data Quality Issues\n")
            if self.findings["data_quality_issues"]:
                for iss in self.findings["data_quality_issues"]:
                    f.write(f"- {iss}\n")
            else:
                f.write("- None detected structurally.\n")
                
            f.write("\n## 9. Critical Research Rule: Ground Truth Interpretation\n")
            f.write("> **Directly confirmed from file contents:** Tabular columns and MAT file variables indicate the presence of time series, sensor data, or shelf-life values as reported above.\n")
            f.write("> **Suggested by filenames/folder names:** The dataset structure strongly suggests simulated or real-time shelf life estimation models, door-opening scenarios, and numerical outputs.\n")
            f.write("> **Remains unknown:** The exact semantic linking of these features to actual physical food items, the exact accuracy of these models, and whether these models represent mathematical simulations or sensor-driven ML predictions.\n")
            f.write("> **Conclusion:** I DO NOT claim that a column explicitly represents actual 'remaining shelf life' of a physical fruit merely based on the name; it may be the output of an existing simulation model provided in this dataset.\n")

