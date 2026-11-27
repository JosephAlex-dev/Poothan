from fastapi.testclient import TestClient
from app.main import app
import io

client = TestClient(app)

def test_inspect_csv():
    # Create a dummy CSV
    csv_content = b"Temperature,Humidity,Day\n25.5,60,1\n26.0,62,2"
    file_obj = io.BytesIO(csv_content)
    file_obj.name = "test.csv"
    
    response = client.post(
        "/api/data/inspect",
        files={"data": ("test.csv", file_obj, "text/csv")}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["detected_format"] == "CSV"
    assert data["row_count"] == 2
    assert data["column_count"] == 3
    assert "Temperature" in data["columns"]

def test_invalid_file_rejection():
    # Try sending a txt file as data
    txt_content = b"Hello world"
    file_obj = io.BytesIO(txt_content)
    
    response = client.post(
        "/api/data/inspect",
        files={"data": ("test.txt", file_obj, "text/plain")}
    )
    
    assert response.status_code == 415 # Unsupported media type
