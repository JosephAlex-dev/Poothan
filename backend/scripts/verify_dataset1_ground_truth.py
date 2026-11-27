import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.append(backend_dir)

from app.services.dataset1_ground_truth_verifier import Dataset1Verifier

def main():
    dataset_path = r"D:\Joseph s Files\Research\Processed Data\Processed Data"
    
    print(f"Running Ground Truth Verification on: {dataset_path}")
    verifier = Dataset1Verifier(dataset_path)
    verifier.verify()
    
    reports_dir = os.path.join(backend_dir, "dataset_reports")
    json_path = os.path.join(reports_dir, "dataset1_ground_truth_verification.json")
    md_path = os.path.join(reports_dir, "dataset1_ground_truth_verification.md")
    
    verifier.generate_json(json_path)
    verifier.generate_md(md_path)
    
    print("\n--- Verification Complete ---")
    print(f"Cross-category duplicates found: {len(verifier.cross_category_duplicates)}")
    print(f"JSON Report: {json_path}")
    print(f"MD Report: {md_path}")

if __name__ == "__main__":
    main()
