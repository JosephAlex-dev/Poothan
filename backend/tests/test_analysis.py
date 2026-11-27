from fastapi.testclient import TestClient
from app.main import app
import io
from PIL import Image

client = TestClient(app)

def create_dummy_image():
    file_obj = io.BytesIO()
    image = Image.new('RGB', size=(100, 100), color=(255, 0, 0))
    image.save(file_obj, 'jpeg')
    file_obj.seek(0)
    return file_obj

def test_analyze_image_stub():
    file_obj = create_dummy_image()
    
    response = client.post(
        "/api/analyze/image",
        files={"image": ("test.jpg", file_obj, "image/jpeg")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["analysisMode"] == "image-only"
    assert data["freshnessStage"] in ["fresh", "semi-fresh", "spoiled", "unknown"]
    assert "isMockData" in data

def test_image_invalid_type():
    txt_content = b"Not an image"
    file_obj = io.BytesIO(txt_content)
    
    response = client.post(
        "/api/analyze/image",
        files={"image": ("test.txt", file_obj, "text/plain")}
    )
    
    assert response.status_code == 415

