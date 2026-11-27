import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.ml.freshness_model import FreshnessPredictor

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    model_path = os.path.join(base_dir, "models", "poothan_freshness_mobilenetv3_best.pth")
    
    predictor = FreshnessPredictor(model_path=model_path)
    
    test_dirs = ["fresh", "semi_fresh", "rotten"]
    
    for cls in test_dirs:
        dir_path = os.path.join(base_dir, "datasets", "processed", "dataset1", "test", cls)
        if not os.path.exists(dir_path):
            continue
            
        files = os.listdir(dir_path)
        if not files:
            continue
            
        img_path = os.path.join(dir_path, files[0])
        
        print(f"\n--- Testing {cls.upper()} ---")
        print(f"Filename: {files[0]}")
        res = predictor.predict(img_path)
        print(f"Predicted class: {res['prediction']}")
        print(f"Confidence: {res['confidence']*100:.2f}%")
        print(f"Probabilities: {res['probabilities']}")

if __name__ == "__main__":
    main()
