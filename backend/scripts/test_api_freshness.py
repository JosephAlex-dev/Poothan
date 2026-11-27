import os
import sys
import argparse
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.main import app
from app.services.ml_service import ml_service

# Ensure model loads on test start
ml_service.load_model()

def main():
    client = TestClient(app)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    test_img_path = os.path.join(base_dir, "datasets", "processed", "dataset1", "test", "fresh", "apple_100_img.jpg")
    
    # Just grab any image in the test/fresh folder for test
    fresh_dir = os.path.join(base_dir, "datasets", "processed", "dataset1", "test", "fresh")
    if os.path.exists(fresh_dir):
        files = os.listdir(fresh_dir)
        if files:
            test_img_path = os.path.join(fresh_dir, files[0])
            
    if not os.path.exists(test_img_path):
        print(f"Error: Could not find test image at {test_img_path}")
        sys.exit(1)
        
    print(f"Testing API with image: {test_img_path}")
    
    with open(test_img_path, "rb") as f:
        response = client.post(
            "/api/analyze/image",
            files={"image": ("test_image.jpg", f, "image/jpeg")}
        )
        
    print(f"HTTP Status: {response.status_code}")
    if response.status_code != 200:
        print("Response:", response.json())
        sys.exit(1)
        
    data = response.json()
    print("Predicted class:", data.get("freshnessStage"))
    print("Confidence:", data.get("confidence"))
    print("Probabilities:", data.get("classProbabilities"))
    print("Model Version:", data.get("modelVersion"))
    print("IsMockData:", data.get("isMockData"))
    print("Estimated Shelf Life:", data.get("estimatedShelfLife"))

if __name__ == "__main__":
    main()
