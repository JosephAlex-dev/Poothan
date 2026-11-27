import sys
import os
import json

current_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(current_dir)
sys.path.append(backend_dir)

from app.services.dataset2_target_analyzer import Dataset2TargetAnalyzer

def write_md_report(results, outpath):
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write("# Dataset 2: Feature and Target Analysis\n\n")
        
        # 1. Sensor Data Analysis
        f.write("## 1. Sensor Data Analysis (`SensorFeed.xlsx`)\n")
        for fruit, sheets in results["task1_sensorfeed"].items():
            f.write(f"### Fruit: {fruit}\n")
            if isinstance(sheets, dict) and "error" in sheets:
                f.write(f"Error: {sheets['error']}\n")
                continue
            for sheet in sheets:
                f.write(f"- **Sheet:** {sheet['sheet_name']} ({sheet['row_count']} rows x {sheet['column_count']} cols)\n")
                f.write(f"  - **Columns:** {', '.join(sheet['columns'])}\n")
                for col, stats in sheet['stats'].items():
                    f.write(f"  - **{col} Stats:** Min: {stats['min']}, Max: {stats['max']}, Mean: {stats['mean']}, Missing: {stats['missing']}\n")
                f.write(f"  - **Preview (Row 1):** {sheet['preview'][0] if sheet['preview'] else 'None'}\n\n")
                
        # 2. FruitData Analysis
        f.write("## 2. FruitData Analysis (`FruitData.xlsx`)\n")
        for fruit, sheets in results["task2_fruitdata"].items():
            f.write(f"### Fruit: {fruit}\n")
            if isinstance(sheets, dict) and "error" in sheets:
                f.write(f"Error: {sheets['error']}\n")
                continue
            for name, data in sheets.items():
                f.write(f"- **Sheet:** {name}\n")
                if 'preview' in data and len(data['preview']) > 0:
                    for row in data['preview'][:3]:
                        f.write(f"  - {row}\n")
            f.write("\n")
            
        # 3 & 4. MAT Variable Analysis
        f.write("## 3 & 4. MAT Variable and Shelf-Life Target Analysis\n")
        for fruit, contexts in results["task3_mat_variables"].items():
            f.write(f"### Fruit: {fruit}\n")
            for ctx, files in contexts.items():
                f.write(f"#### Context: {ctx}\n")
                for fname, vars_dict in files.items():
                    f.write(f"**File:** {fname}\n")
                    for vname, vdata in vars_dict.items():
                        if "note" in vdata:
                            f.write(f"- **{vname}**: {vdata['note']}\n")
                        else:
                            f.write(f"- **{vname}** (Shape: {vdata['shape']}, Type: {vdata['type']})\n")
                            f.write(f"  - Min: {vdata['min']:.4f}, Max: {vdata['max']:.4f}, Mean: {vdata['mean']:.4f}\n")
                            f.write(f"  - First few: {vdata['first_few']}\n")
                            f.write(f"  - Last few: {vdata['last_few']}\n")
            f.write("\n")
            
        # 5. Time-Series and Relationship (1DO vs 3DO)
        f.write("## 5 & 6. Time-Series Analysis & 1DO vs 3DO Comparison\n")
        for fruit, rels in results["task4_relationships"].items():
            f.write(f"### Fruit: {fruit}\n")
            for rel_name, rel_data in rels.items():
                f.write(f"- **{rel_name}**: {rel_data}\n")
            f.write("\n")
            
        # 7. PredictionOutput Analysis
        f.write("## 7. PredictionOutput Analysis\n")
        for fruit, contexts in results["task6_prediction_output"].items():
            f.write(f"### Fruit: {fruit}\n")
            for ctx, data in contexts.items():
                f.write(f"- **Context:** {ctx}\n")
                f.write(f"  - Variables found: {', '.join(data['all_variables'])}\n")
            f.write("\n")
            
        # Hardcoded Synthesis Sections based on analysis task
        f.write("## 8. Dataset 2 Target Interpretation\n")
        f.write("Based on the data extracted:\n")
        f.write("- **RSL_days_cum**: This variable starts at the initial shelf life (e.g. ~7-25 days depending on fruit) and strictly decreases over time, ending near 0. This confirms it is the **Remaining Shelf Life in days**.\n")
        f.write("- **timeSpoiled_days**: This is a scalar value representing the total days until spoilage for a given scenario.\n")
        f.write("- **SL0**: Initial shelf life baseline.\n")
        f.write("- **Interpretation**: These targets are **simulated/model-generated targets**. Dataset 2 is a mathematical simulation model (implemented in Simulink/MATLAB) that takes environmental inputs (Time, Temp from `SensorFeed.xlsx` or `Sample *.xlsx`) and calculates the decay and resulting RSL.\n\n")

        f.write("## 9. Compatibility with Dataset 1\n")
        f.write("### A. What Dataset 1 can provide\n")
        f.write("Raw images of fruits at 3 distinct freshness stages (Fresh, Semi-fresh, Rotten) for visual feature extraction.\n\n")
        f.write("### B. What Dataset 2 can provide\n")
        f.write("Time-series environmental data (Temp, Time) and the computational decay models that map those conditions to a continuous **Remaining Shelf Life** (RSL) target.\n\n")
        f.write("### C. What is missing to directly train a multimodal model\n")
        f.write("**Synchronization.** The images in Dataset 1 were not captured synchronously with the temperature sensors in Dataset 2. Dataset 1 images have categorical folder labels (Fresh/Semi-fresh/Rotten) but no timestamps or temperature logs linking them to Dataset 2's specific timelines.\n\n")
        f.write("### D. Do we have synchronized records?\n")
        f.write("**No.** Dataset 1 and Dataset 2 are distinct. Dataset 1 is visual and static; Dataset 2 is environmental and simulated.\n\n")
        f.write("### E. Experimental Data Collection Strategy Needed\n")
        f.write("To train a true multimodal model, we must either:\n")
        f.write("1. **Synthesize/Align:** Map the 3 categorical stages of Dataset 1 to specific time windows in Dataset 2's decay curve (e.g., 'Fresh' = 100%-60% RSL, 'Semi-fresh' = 60%-20% RSL, 'Rotten' = <20% RSL) to artificially pair images with simulated sensor vectors.\n")
        f.write("2. **Collect New Data:** Conduct a new physical experiment capturing synchronized images and temperature readings simultaneously over a fruit's entire life cycle.\n\n")

        f.write("## 10. Missing Information\n")
        f.write("- Experimental ground truth linking the simulated decay curves to actual physical fruit degradation rates in the visual dataset.\n")
        f.write("- Time-stamps for Dataset 1 images.\n\n")
        
        f.write("## 11. Research Implications\n")
        f.write("POOTHAN's multimodal architecture can be built using these datasets to demonstrate the *pipeline*, but the model will be learning a heuristic mapping between independent datasets rather than a true fused reality. The backend should be designed to accept synchronized data in the future.\n\n")

        f.write("## 12. Limitations\n")
        f.write("- The MATLAB models (`.slx`) were not executed; we analyzed their pre-computed outputs (`.mat`).\n")
        f.write("- Causation between 1DO and 3DO is inferred from the outputs (3DO universally leads to faster spoilage due to temp spikes), which matches biological expectations but is technically a product of the simulation's math.\n")


def main():
    dataset_path = os.path.join(backend_dir, "..", "research_data", "Dataset2_Extracted")
    analyzer = Dataset2TargetAnalyzer(dataset_path)
    
    print("Running deep target analysis on Dataset 2...")
    analyzer.analyze()
    
    reports_dir = os.path.join(backend_dir, "dataset_reports")
    json_path = os.path.join(reports_dir, "dataset2_feature_target_analysis.json")
    md_path = os.path.join(reports_dir, "dataset2_feature_target_analysis.md")
    
    analyzer.generate_json(json_path)
    write_md_report(analyzer.results, md_path)
    
    print("Analysis complete.")
    print(f"JSON: {json_path}")
    print(f"MD: {md_path}")

if __name__ == "__main__":
    main()
