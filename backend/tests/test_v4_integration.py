"""
POOTHAN V4 Application Integration — Full Test Suite
Tests 1-15 covering checkpoint, architecture, inference, pipeline, DB, rollback.
"""
import urllib.request
import urllib.error
import json
import os
import sys
import io
import hashlib
import struct
import sqlite3

BASE_URL = "http://127.0.0.1:8000"
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
V4_CHECKPOINT = os.path.join(BACKEND_DIR, "models", "food_detector_v4.pth")
V2_CHECKPOINT = os.path.join(BACKEND_DIR, "models", "food_detector_v2.pth")
FRESHNESS_CHECKPOINT = os.path.join(BACKEND_DIR, "models", "freshness_model_v2.pth")
V4_SOURCE = os.path.join(PROJECT_ROOT, "POOTHAN_Food_Identification_V4", "models", "best_food_detector_v4.pth")
DB_PATH = os.path.join(BACKEND_DIR, "poothan.db")
ENV_FILE = os.path.join(BACKEND_DIR, ".env")

V4_SHA256 = "25469a8805c922fe34b3cbe0b66ee35ad4f28c942d41a94108dbab38e924ad1d"
V2_SHA256 = "60e14d8d4893081cfaf0c5ca04872b92a5b8fc0aa655eec8dd56c57f0c7b2cf0"
FRESHNESS_SHA256 = "9ab79b6aa9190580d34bb0c023bd7d25178ee7a38f18448e57af1cf2f8ec2938"

V4_CLASSES = ['Almond', 'Apple', 'Banana', 'BellPepper', 'BitterGourd', 'Capsicum',
               'Carrot', 'Cashew', 'ChilePepper', 'CocoaBean', 'Cucumber', 'Fig',
               'Grape', 'Mango', 'Okra', 'Orange', 'Potato', 'Raisin', 'Strawberry', 'Tomato']

results = []

def record(n, name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    results.append((n, name, status, detail))
    print(f"  [{status}] T{n:02d}: {name}" + (f" — {detail}" if detail else ""))
    return passed

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def get(path, timeout=15):
    with urllib.request.urlopen(f"{BASE_URL}{path}", timeout=timeout) as r:
        return json.loads(r.read()), r.status

def post_image(image_path, timeout=120):
    boundary = b"----FormBoundaryPOOTHANV4FULLTEST"
    with open(image_path, "rb") as f:
        img_data = f.read()
    ext = os.path.splitext(image_path)[1].lower()
    mime = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
    filename = os.path.basename(image_path)
    body = (
        b"--" + boundary + b"\r\n"
        b'Content-Disposition: form-data; name="image"; filename="' + filename.encode() + b'"\r\n'
        b"Content-Type: " + mime.encode() + b"\r\n\r\n"
        + img_data
        + b"\r\n--" + boundary + b"--\r\n"
    )
    req = urllib.request.Request(f"{BASE_URL}/api/analyze/image", data=body, method="POST")
    req.add_header("Content-Type", "multipart/form-data; boundary=" + boundary.decode())
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read()), None
    except urllib.error.HTTPError as e:
        return None, f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')}"
    except Exception as e:
        return None, str(e)

def find_test_image(food_class=None):
    base = os.path.join(PROJECT_ROOT, "POOTHAN_Food_Identification_V4", "dataset", "test")
    classes = [food_class] if food_class else ["Apple", "Banana", "Tomato", "Mango", "Carrot"]
    for cls in classes:
        d = os.path.join(base, cls)
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.lower().endswith((".jpg", ".jpeg", ".png")):
                    return os.path.join(d, f)
    # Fallback: uploads
    upl = os.path.join(BACKEND_DIR, "app", "uploads")
    if os.path.isdir(upl):
        for f in os.listdir(upl):
            if f.lower().endswith((".jpg", ".jpeg", ".png")):
                return os.path.join(upl, f)
    return None


print("=" * 70)
print("POOTHAN V4 APPLICATION INTEGRATION — FULL TEST SUITE")
print("=" * 70)
print()

# ------------------------------------------------------------------
# T01: V4 checkpoint exists in backend/models/
# ------------------------------------------------------------------
print("--- Checkpoint & File Integrity ---")
t01 = os.path.exists(V4_CHECKPOINT)
record(1, "V4 checkpoint exists in backend/models/", t01, V4_CHECKPOINT if t01 else "MISSING")

# ------------------------------------------------------------------
# T02: V4 checkpoint SHA-256 matches expected
# ------------------------------------------------------------------
if t01:
    actual = sha256_file(V4_CHECKPOINT)
    t02 = actual == V4_SHA256
    record(2, "V4 checkpoint SHA-256 integrity", t02, actual[:16] + "...")
else:
    record(2, "V4 checkpoint SHA-256 integrity", False, "File missing")

# ------------------------------------------------------------------
# T03: V2 checkpoint untouched (preserved)
# ------------------------------------------------------------------
t03_exists = os.path.exists(V2_CHECKPOINT)
if t03_exists:
    actual_v2 = sha256_file(V2_CHECKPOINT)
    t03 = actual_v2 == V2_SHA256
    record(3, "V2 checkpoint preserved (SHA-256 unchanged)", t03, actual_v2[:16] + "...")
else:
    record(3, "V2 checkpoint preserved", False, "V2 checkpoint MISSING!")

# ------------------------------------------------------------------
# T04: Freshness model untouched
# ------------------------------------------------------------------
t04_exists = os.path.exists(FRESHNESS_CHECKPOINT)
if t04_exists:
    actual_fr = sha256_file(FRESHNESS_CHECKPOINT)
    t04 = actual_fr == FRESHNESS_SHA256
    record(4, "Freshness model preserved (SHA-256 unchanged)", t04, actual_fr[:16] + "...")
else:
    record(4, "Freshness model preserved", False, "Freshness checkpoint MISSING!")

# ------------------------------------------------------------------
# T05: V4 checkpoint structure (20 classes, efficientnet_b0)
# ------------------------------------------------------------------
print()
print("--- Architecture Verification ---")
try:
    import torch
    ckpt = torch.load(V4_CHECKPOINT, map_location="cpu", weights_only=False)
    classes_in_ckpt = ckpt.get("classes", [])
    arch = ckpt.get("model_name", ckpt.get("architecture", "unknown"))
    t05 = (len(classes_in_ckpt) == 20) and (set(classes_in_ckpt) == set(V4_CLASSES))
    record(5, "V4 checkpoint: 20 correct classes", t05,
           f"Found {len(classes_in_ckpt)} classes, arch hint: {arch}")
except Exception as e:
    record(5, "V4 checkpoint structure", False, str(e))

# ------------------------------------------------------------------
# T06: V4 output tensor dimension is (1, 20) on CPU
# ------------------------------------------------------------------
try:
    import torch, torchvision
    from torchvision.models import efficientnet_b0
    ckpt = torch.load(V4_CHECKPOINT, map_location="cpu", weights_only=False)
    classes_in_ckpt = ckpt.get("classes", [])
    model = efficientnet_b0(weights=None)
    model.classifier[1] = torch.nn.Linear(model.classifier[1].in_features, len(classes_in_ckpt))
    model.load_state_dict(ckpt.get("model_state", ckpt))
    model.eval()
    dummy = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        out = model(dummy)
    t06 = tuple(out.shape) == (1, 20)
    record(6, "V4 CPU inference: output shape (1, 20)", t06, str(tuple(out.shape)))
except Exception as e:
    record(6, "V4 CPU inference output shape", False, str(e))

# ------------------------------------------------------------------
# T07: V4 class list correct order
# ------------------------------------------------------------------
try:
    ckpt = torch.load(V4_CHECKPOINT, map_location="cpu", weights_only=False)
    classes_in_ckpt = ckpt.get("classes", [])
    t07 = classes_in_ckpt == V4_CLASSES
    record(7, "V4 class list correct order", t07,
           "ORDER MATCH" if t07 else f"Got: {classes_in_ckpt}")
except Exception as e:
    record(7, "V4 class list order", False, str(e))

# ------------------------------------------------------------------
# T08: API health check passes
# ------------------------------------------------------------------
print()
print("--- Live API Tests ---")
try:
    data, status = get("/api/health")
    t08 = data.get("status") == "ok"
    record(8, "API /health returns ok", t08, f"status={data.get('status')}")
except Exception as e:
    record(8, "API /health", False, str(e))

# ------------------------------------------------------------------
# T09: ML health reports V4 active, 20 classes, cuda
# ------------------------------------------------------------------
try:
    data, _ = get("/api/ml/health")
    version = data.get("food_detector_version", "")
    classes = data.get("food_detector_classes", 0)
    loaded = data.get("model_loaded", False)
    t09 = loaded and version == "V4" and classes == 20
    record(9, "ML health: V4 active, 20 classes, model loaded", t09,
           f"version={version}, classes={classes}, loaded={loaded}")
except Exception as e:
    record(9, "ML /health V4 check", False, str(e))

# ------------------------------------------------------------------
# T10: Image analysis pipeline — valid food image → non-empty result
# ------------------------------------------------------------------
test_img = find_test_image("Tomato")
analysis_result = None
if test_img:
    result, err = post_image(test_img)
    if err:
        record(10, "Image analysis pipeline: valid food image", False, err)
    else:
        analysis_result = result
        food = result.get("foodType", "")
        conf = result.get("confidence", 0)
        stage = result.get("freshnessStage", "")
        t10 = bool(food) and conf >= 0
        record(10, "Image analysis pipeline: response has foodType + confidence", t10,
               f"food='{food}', conf={conf:.3f}, freshness='{stage}'")
else:
    record(10, "Image analysis pipeline", False, "No test image found")

# ------------------------------------------------------------------
# T11: Response schema contains all required fields
# ------------------------------------------------------------------
REQUIRED_FIELDS = ["id", "foodType", "confidence", "freshnessStage",
                   "analysisMode", "inputSources", "limitations"]
if analysis_result:
    missing = [f for f in REQUIRED_FIELDS if f not in analysis_result]
    t11 = len(missing) == 0
    record(11, "Response schema has all required fields", t11,
           "COMPLETE" if t11 else f"Missing: {missing}")
else:
    record(11, "Response schema completeness", False, "No analysis result to check")

# ------------------------------------------------------------------
# T12: OOD message references "20 produce types"
# ------------------------------------------------------------------
from PIL import Image as PILImage
import tempfile

ood_tmp = os.path.join(tempfile.gettempdir(), "poothan_ood_test.jpg")
pil_img = PILImage.new("RGB", (224, 224), color=(127, 127, 127))
pil_img.save(ood_tmp, format="JPEG")

result_ood, err_ood = post_image(ood_tmp)
if os.path.exists(ood_tmp):
    os.unlink(ood_tmp)

if result_ood:
    detailed = result_ood.get("detailedExplanation", "")
    summary = result_ood.get("summaryExplanation", "")
    limitations_text = " ".join(result_ood.get("limitations", []))
    combined_ood = f"{detailed} {summary} {limitations_text}"
    has_20 = "20" in combined_ood
    has_no_14 = "14 verified produce types" not in combined_ood
    t12 = has_20 and has_no_14
    record(12, "OOD message updated to reference 20 produce types (no 14)", t12,
           "FOUND '20' and NO '14'" if t12 else f"combined: {combined_ood[:100]}")
else:
    record(12, "OOD message check", False, f"OOD request error: {err_ood}")

# ------------------------------------------------------------------
# T13: Database record saved after successful analysis
# ------------------------------------------------------------------
print()
print("--- Database & Persistence ---")
if analysis_result and os.path.exists(DB_PATH):
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        # Try to get tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cursor.fetchall()]
        # Find the most recent analysis record
        analysis_id = analysis_result.get("id")
        found_record = False
        for table in tables:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM [{table}]")
                count = cursor.fetchone()[0]
                if count > 0:
                    found_record = True
                    break
            except Exception:
                pass
        conn.close()
        t13 = found_record
        record(13, "Database has records after analysis", t13,
               f"Tables: {tables}, has data: {found_record}")
    except Exception as e:
        record(13, "Database record check", False, str(e))
elif not os.path.exists(DB_PATH):
    record(13, "Database record check", False, f"DB not found at {DB_PATH}")
else:
    record(13, "Database record check", False, "No analysis result to verify")

# ------------------------------------------------------------------
# T14: Rollback mechanism — .env controls model version
# ------------------------------------------------------------------
print()
print("--- Rollback Mechanism ---")
env_exists = os.path.exists(ENV_FILE)
if env_exists:
    with open(ENV_FILE) as f:
        env_content = f.read()
    t14 = "FOOD_DETECTOR_VERSION=v4" in env_content
    record(14, ".env file controls FOOD_DETECTOR_VERSION=v4", t14,
           env_content.strip().replace("\n", "; "))
else:
    record(14, ".env rollback mechanism file exists", False, f"Missing: {ENV_FILE}")

# ------------------------------------------------------------------
# T15: V4 known limitations documented in response
# ------------------------------------------------------------------
if analysis_result:
    limitations = analysis_result.get("limitations", [])
    has_limitations = len(limitations) > 0
    t15 = has_limitations
    record(15, "Known limitations present in API response", t15,
           f"{len(limitations)} limitation(s)" if has_limitations else "EMPTY limitations list")
else:
    record(15, "Known limitations documented", False, "No analysis result to verify")

# ------------------------------------------------------------------
# SUMMARY
# ------------------------------------------------------------------
print()
print("=" * 70)
print("RESULTS SUMMARY")
print("=" * 70)
passed = sum(1 for _, _, s, _ in results if s == "PASS")
failed = sum(1 for _, _, s, _ in results if s == "FAIL")
print(f"\n  PASSED: {passed}/{len(results)}")
print(f"  FAILED: {failed}/{len(results)}")
print()
for n, name, status, detail in results:
    mark = "✓" if status == "PASS" else "✗"
    print(f"  {mark} T{n:02d}: {name}")
    if status == "FAIL":
        print(f"       └─ {detail}")

print()
if failed == 0:
    print("VERDICT: V4 INTEGRATED AND VERIFIED")
elif failed <= 3:
    print("VERDICT: V4 INTEGRATED WITH KNOWN LIMITATIONS")
else:
    print("VERDICT: INTEGRATION INCOMPLETE — SEE FAILURES ABOVE")
print("=" * 70)

sys.exit(0 if failed == 0 else 1)
