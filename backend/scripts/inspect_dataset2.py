import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.append(backend_dir)

from app.services.dataset2_inspector import Dataset2Inspector

def main():
    dataset_path = os.path.join(backend_dir, "..", "research_data", "Dataset2_Extracted")
    
    if not os.path.exists(dataset_path):
        print(f"Error: Dataset path does not exist: {dataset_path}")
        return

    print(f"Starting Dataset 2 inspection on: {dataset_path}")
    
    inspector = Dataset2Inspector(dataset_path)
    inspector.inspect()
    
    reports_dir = os.path.join(backend_dir, "dataset_reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    json_path = os.path.join(reports_dir, "dataset2_report.json")
    md_path = os.path.join(reports_dir, "dataset2_report.md")
    
    inspector.generate_json_report(json_path)
    inspector.generate_md_report(md_path)
    
    print("\n--- Inspection Complete ---")
    print(f"Total Files: {inspector.total_files}")
    for k, v in inspector.file_types.items():
        print(f"  {k or 'No Ext'}: {v}")
        
    print("\nMajor Findings:")
    for k, v in inspector.findings.items():
        if k != "data_quality_issues":
            print(f"  {k.replace('_', ' ').title()}: {v}")
            
    if inspector.findings["data_quality_issues"]:
        print("\nData Quality Issues:")
        for iss in inspector.findings["data_quality_issues"]:
            print(f"  - {iss}")
            
    print(f"\nReports saved to:")
    print(f" - {json_path}")
    print(f" - {md_path}")

if __name__ == "__main__":
    main()
