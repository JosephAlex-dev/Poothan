import os
import scipy.io
import json

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "..", "research_data", "Dataset2_Extracted", "A Real-Time Shelf-Life Estimation Model")

groups = []
for root, dirs, files in os.walk(data_dir):
    for f in files:
        if f.endswith('.mat') and ('Numerical' in f or 'QnD' in f):
            groups.append(os.path.join(root, f))

print(f"Found {len(groups)} MAT files.")
for g in groups:
    rel_path = os.path.relpath(g, data_dir)
    print(rel_path)
