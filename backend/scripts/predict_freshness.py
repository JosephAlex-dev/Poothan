import os
import sys
import argparse

# Add backend directory to path to import app.ml
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ml.freshness_model import FreshnessPredictor

def main():
    parser = argparse.ArgumentParser(description="POOTHAN Standalone Freshness Inference Script")
    parser.add_argument("--image", type=str, required=True, help="Path to the image to classify")
    parser.add_argument("--model", type=str, default=r"backend\models\poothan_freshness_mobilenetv3_best.pth", help="Path to the trained model checkpoint")
    
    args = parser.parse_args()

    # Validate model path relative to current dir or absolute
    model_path = args.model
    if not os.path.exists(model_path):
        # try relative to the script
        model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "poothan_freshness_mobilenetv3_best.pth")
        
    print("POOTHAN FRESHNESS INFERENCE\n")
    print(f"Image:\n{os.path.basename(args.image)}\n")

    try:
        predictor = FreshnessPredictor(model_path=model_path)
    except Exception as e:
        print(f"Error loading model: {e}")
        sys.exit(1)

    try:
        result = predictor.predict(args.image)
    except Exception as e:
        print(f"Error processing image: {e}")
        sys.exit(1)

    device_str = result['gpu_name'] if result['gpu_name'] else result['device_used']
    
    print(f"Device:\n{device_str}\n")
    print(f"Prediction:\n{result['prediction']}\n")
    print(f"Confidence:\n{result['confidence'] * 100:.2f}%\n")
    
    print("Probabilities:")
    print(f"Fresh: {result['probabilities']['Fresh'] * 100:.2f}%")
    print(f"Semi-fresh: {result['probabilities']['Semi-fresh'] * 100:.2f}%")
    print(f"Rotten: {result['probabilities']['Rotten'] * 100:.2f}%")

if __name__ == "__main__":
    main()
