import sys
import os

# Add backend directory to sys.path so we can import app modules
current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.append(backend_dir)

from app.services.dataset_inspector import DatasetInspector

def main():
    # Hardcoded path based on discovery
    dataset_path = r"D:\Joseph s Files\Research\Processed Data\Processed Data"
    
    if not os.path.exists(dataset_path):
        print(f"Error: Dataset path does not exist: {dataset_path}")
        return

    print(f"Starting inspection on: {dataset_path}")
    print("This may take a few minutes depending on dataset size...")
    
    inspector = DatasetInspector(dataset_path)
    inspector.inspect()
    
    # Reports
    reports_dir = os.path.join(backend_dir, "dataset_reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    json_path = os.path.join(reports_dir, "dataset1_report.json")
    md_path = os.path.join(reports_dir, "dataset1_report.md")
    
    inspector.generate_json_report(json_path)
    inspector.generate_md_report(md_path)
    
    print("\n--- Inspection Complete ---")
    print(f"Total Images: {inspector.total_images}")
    print(f"Valid Images: {inspector.valid_images}")
    print(f"Corrupt Images: {inspector.corrupt_images}")
    
    dupes_count = sum(len(p)-1 for p in inspector.duplicates)
    print(f"Duplicate Files: {dupes_count}")
    
    print("\nFood Types found:")
    for ft, count in inspector.food_types.items():
        print(f"  - {ft}: {count}")
        
    print("\nFreshness Categories found:")
    for cat, count in inspector.freshness_categories.items():
        print(f"  - {cat}: {count}")
        
    print("\nNumeric Ranges extracted:")
    for rng, count in inspector.numeric_ranges.items():
        print(f"  - {rng}: {count}")
        
    print(f"\nDetailed reports saved to:")
    print(f" - {json_path}")
    print(f" - {md_path}")
    
    print("\nExplicit shelf-life ground truth: Not verified. (Numeric ranges found but semantic meaning unverified)")

if __name__ == "__main__":
    main()
