import os
import json
import pandas as pd
import numpy as np
import scipy.io as sio
import h5py

class Dataset2TargetAnalyzer:
    def __init__(self, dataset_path):
        self.dataset_path = dataset_path
        self.fruits = [d for d in os.listdir(dataset_path) if os.path.isdir(os.path.join(dataset_path, d))]
        self.results = {
            "task1_sensorfeed": {},
            "task2_fruitdata": {},
            "task3_mat_variables": {},
            "task4_relationships": {},
            "task5_samples": {},
            "task6_prediction_output": {}
        }
        
    def safe_stat(self, arr, stat_type):
        try:
            arr_np = np.array(arr, dtype=float)
            arr_np = arr_np[~np.isnan(arr_np)]
            if len(arr_np) == 0: return None
            if stat_type == 'min': return float(np.min(arr_np))
            if stat_type == 'max': return float(np.max(arr_np))
            if stat_type == 'mean': return float(np.mean(arr_np))
        except:
            return None
            
    def analyze(self):
        for fruit in self.fruits:
            fruit_path = os.path.join(self.dataset_path, fruit)
            
            # Task 1 & 2: Excel files in Input Files
            input_path = os.path.join(fruit_path, "Input Files")
            if os.path.exists(input_path):
                for f in os.listdir(input_path):
                    f_path = os.path.join(input_path, f)
                    if f == "SensorFeed.xlsx":
                        self.analyze_sensorfeed(fruit, f_path)
                    elif f == "FruitData.xlsx":
                        self.analyze_fruitdata(fruit, f_path)
                    elif f.startswith("Sample") and f.endswith(".xlsx"):
                        self.analyze_sample_excel(fruit, f_path, f)
                        
            # Task 3 & 4 & 6: MAT files
            for root, _, files in os.walk(fruit_path):
                for f in files:
                    if f.endswith(".mat"):
                        mat_path = os.path.join(root, f)
                        rel_context = os.path.relpath(root, fruit_path) # e.g. "Results - 1DO"
                        self.analyze_mat_file(fruit, rel_context, mat_path, f)
                        
        self.compute_relationships()

    def analyze_sensorfeed(self, fruit, filepath):
        try:
            xl = pd.ExcelFile(filepath)
            sheets_info = []
            for sheet in xl.sheet_names:
                df = pd.read_excel(filepath, sheet_name=sheet)
                cols = list(df.columns.astype(str))
                numeric_df = df.select_dtypes(include='number')
                
                stats = {}
                for col in numeric_df.columns:
                    stats[col] = {
                        "min": self.safe_stat(df[col], 'min'),
                        "max": self.safe_stat(df[col], 'max'),
                        "mean": self.safe_stat(df[col], 'mean'),
                        "missing": int(df[col].isna().sum())
                    }
                    
                preview = df.head(3).astype(str).to_dict(orient='records')
                
                sheets_info.append({
                    "sheet_name": sheet,
                    "row_count": len(df),
                    "column_count": len(cols),
                    "columns": cols,
                    "stats": stats,
                    "preview": preview
                })
            self.results["task1_sensorfeed"][fruit] = sheets_info
        except Exception as e:
            self.results["task1_sensorfeed"][fruit] = {"error": str(e)}

    def analyze_fruitdata(self, fruit, filepath):
        try:
            xl = pd.ExcelFile(filepath)
            data = {}
            for sheet in xl.sheet_names:
                df = pd.read_excel(filepath, sheet_name=sheet)
                # Keep it light, just grab first few rows and cols to identify biological constants
                data[sheet] = {
                    "columns": list(df.columns.astype(str)),
                    "preview": df.head(10).astype(str).to_dict(orient='records')
                }
            self.results["task2_fruitdata"][fruit] = data
        except Exception as e:
            self.results["task2_fruitdata"][fruit] = {"error": str(e)}

    def analyze_sample_excel(self, fruit, filepath, filename):
        try:
            df = pd.read_excel(filepath)
            cols = list(df.columns.astype(str))
            num_cols = df.select_dtypes(include='number').columns
            stats = {}
            for col in num_cols:
                stats[col] = {
                    "min": self.safe_stat(df[col], 'min'),
                    "max": self.safe_stat(df[col], 'max')
                }
            
            if fruit not in self.results["task5_samples"]:
                self.results["task5_samples"][fruit] = {}
                
            self.results["task5_samples"][fruit][filename] = {
                "rows": len(df),
                "columns": cols,
                "stats": stats,
                "preview": df.head(2).astype(str).to_dict(orient='records')
            }
        except Exception as e:
            pass

    def load_mat_variables(self, filepath):
        vars_dict = {}
        try:
            mat = sio.loadmat(filepath)
            for k, v in mat.items():
                if not k.startswith('__'):
                    vars_dict[k] = v
            return vars_dict
        except:
            pass
        # Fallback to h5py
        try:
            with h5py.File(filepath, 'r') as f:
                for k in f.keys():
                    if not k.startswith('#'):
                        vars_dict[k] = np.array(f[k])
            return vars_dict
        except:
            return {}

    def analyze_mat_file(self, fruit, context, filepath, filename):
        vars_dict = self.load_mat_variables(filepath)
        if not vars_dict: return
        
        target_keys = ['RSL_days', 'RSL_hrs', 'RSL_days_cum', 'SL0', 'MSL', 'timeSpoiled_days', 'time_rt', 'Tamb', 'pulpTemp', 'simulatedTemp']
        
        extracted = {}
        for k in target_keys:
            if k in vars_dict:
                v = vars_dict[k]
                try:
                    if hasattr(v, 'shape'):
                        shape = list(v.shape)
                        v_np = np.array(v, dtype=float).flatten()
                        v_np = v_np[~np.isnan(v_np)]
                        if len(v_np) > 0:
                            extracted[k] = {
                                "shape": shape,
                                "type": str(v.dtype) if hasattr(v, 'dtype') else type(v).__name__,
                                "min": float(np.min(v_np)),
                                "max": float(np.max(v_np)),
                                "mean": float(np.mean(v_np)),
                                "first_few": [float(x) for x in v_np[:3]],
                                "last_few": [float(x) for x in v_np[-3:]]
                            }
                        else:
                            extracted[k] = {"shape": shape, "note": "Empty or all NaN"}
                except:
                    extracted[k] = {"note": "Could not parse values"}
        
        if filename == "PredictionOutput.mat":
            if fruit not in self.results["task6_prediction_output"]:
                self.results["task6_prediction_output"][fruit] = {}
            self.results["task6_prediction_output"][fruit][context] = {
                "all_variables": list(vars_dict.keys()),
                "extracted_targets": extracted
            }
        else:
            if fruit not in self.results["task3_mat_variables"]:
                self.results["task3_mat_variables"][fruit] = {}
            if context not in self.results["task3_mat_variables"][fruit]:
                self.results["task3_mat_variables"][fruit][context] = {}
            self.results["task3_mat_variables"][fruit][context][filename] = extracted

    def compute_relationships(self):
        # Compare 1DO vs 3DO timeSpoiled_days for each fruit
        rels = {}
        for fruit, contexts in self.results["task3_mat_variables"].items():
            fruit_rels = {}
            do1 = contexts.get("Results - 1DO", {}).get("Numerical-v14.mat", {})
            do3 = contexts.get("Results - 3DO", {}).get("Numerical-v14.mat", {})
            
            if 'timeSpoiled_days' in do1 and 'timeSpoiled_days' in do3:
                try:
                    t1 = do1['timeSpoiled_days']['mean']
                    t3 = do3['timeSpoiled_days']['mean']
                    fruit_rels["1DO_vs_3DO_SpoiledDays"] = {
                        "1DO": t1,
                        "3DO": t3,
                        "observation": "3DO spoils faster" if t3 < t1 else "1DO spoils faster or equal"
                    }
                except: pass
                
            if 'RSL_days_cum' in do1:
                try:
                    first = do1['RSL_days_cum']['first_few'][0]
                    last = do1['RSL_days_cum']['last_few'][-1]
                    fruit_rels["RSL_Trend_1DO"] = {
                        "start_RSL": first,
                        "end_RSL": last,
                        "decreases_over_time": last < first
                    }
                except: pass
                
            rels[fruit] = fruit_rels
        self.results["task4_relationships"] = rels

    def generate_json(self, outpath):
        with open(outpath, 'w') as f:
            json.dump(self.results, f, indent=2)
