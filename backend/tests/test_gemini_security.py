"""
Security, Path Confinement, and Gemini AI Integration Tests for POOTHAN.
"""
import io
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.gemini_credentials import (
    load_gemini_credentials,
    parse_gemini_credential_text,
    resolve_secure_credential_path,
)
from app.utils.logging import redact_secrets
from app.utils.path_security import (
    resolve_confined_path,
    sanitize_category_name,
    sanitize_identifier,
)

client = TestClient(app)


def test_parse_gemini_credential_file_metadata():
    sample = (
        "API Key-AQ.FakeExampleKey1234567890\n"
        "Name\n"
        "Poothan\n"
        "Project name\n"
        "projects/904806145571\n"
        "Project number\n"
        "904806145571\n"
    )
    parsed = parse_gemini_credential_text(sample)
    assert parsed["api_key"] == "AQ.FakeExampleKey1234567890"
    assert parsed["name"] == "Poothan"
    assert parsed["project_name"] == "projects/904806145571"
    assert parsed["project_number"] == "904806145571"


def test_gemini_credentials_never_expose_raw_key():
    creds = load_gemini_credentials()
    meta = creds.safe_metadata()
    assert meta["name"] == "Poothan"
    assert isinstance(meta["project_name"], str)
    assert isinstance(meta["project_number"], str)
    assert "api_key" not in meta
    if creds.is_configured:
        assert creds.api_key not in repr(creds)
        assert creds.api_key not in str(meta)


def test_credential_path_confinement_blocks_traversal():
    with pytest.raises(ValueError):
        resolve_secure_credential_path("../../etc/passwd")
    with pytest.raises(ValueError):
        resolve_secure_credential_path("backend/app/main.py")
    with pytest.raises(ValueError):
        resolve_secure_credential_path(r"C:\Windows\System32\drivers\etc\hosts")


def test_path_confinement_blocks_escape():
    base = Path(__file__).resolve().parent
    with pytest.raises(ValueError):
        resolve_confined_path(base, "../app/config.py")
    with pytest.raises(ValueError):
        resolve_confined_path(base, "/etc/passwd")
    with pytest.raises(ValueError):
        resolve_confined_path(base, r"C:\Windows\System32\drivers\etc\hosts")
    with pytest.raises(ValueError):
        resolve_confined_path(base, "sub\x00evil")


def test_sanitizers_reject_dangerous_inputs():
    assert sanitize_identifier("analysis_12ab34cd") == "analysis_12ab34cd"
    with pytest.raises(ValueError):
        sanitize_identifier("../evil")

    assert sanitize_category_name("Bell Pepper") == "Bell Pepper"
    with pytest.raises(ValueError):
        sanitize_category_name("../../models")


def test_secret_redaction():
    leaked = "Error calling https://example.com?key=AQ.Ab8RN6SecretTestKey1234567890"
    cleaned = redact_secrets(leaked)
    assert "AQ.Ab8RN6SecretTestKey1234567890" not in cleaned
    assert "[REDACTED" in cleaned


def test_gemini_health_endpoint_is_safe():
    res = client.get("/api/gemini/health")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "Poothan"
    assert isinstance(body["project_name"], str)
    assert isinstance(body["project_number"], str)
    assert "api_key" not in body
    assert "AQ.Ab8RN6" not in str(body)


def test_delete_history_requires_admin_auth():
    res = client.delete("/api/data/history")
    assert res.status_code == 403


def test_training_curate_requires_admin_auth():
    res = client.post("/api/training/curate-corrections", json={"dataset_subpath": "dataset/train"})
    assert res.status_code == 403


def test_training_status_endpoint():
    res = client.get("/api/training/status")
    assert res.status_code == 200
    data = res.json()
    assert "gemini" in data
    assert "correction_dataset_images" in data


def test_feedback_correction_blocks_path_traversal():
    res = client.post(
        "/api/feedback/correction",
        json={"analysis_id": "../evil", "corrected_food_type": "../../hack"},
    )
    assert res.status_code == 400


def test_data_analyze_endpoint_uses_arrhenius_and_gemini():
    csv_bytes = b"Temperature,Humidity,Days\n28.0,88.0,2\n"
    with patch(
        "app.services.gemini_service.gemini_service.analyze_telemetry",
        return_value={
            "freshness_stage": "semi-fresh",
            "freshness_score": 0.58,
            "summary_explanation": "Elevated ambient temperature accelerates respiration.",
            "detailed_explanation": "At 28C and 88% RH, spoilage rate exceeds 20C baseline.",
            "why_this_result": ["High thermal stress at 28C", "High humidity promotes fungal risk"],
            "recommendation": "Move produce to cool storage promptly.",
            "confidence": 0.85,
            "_gemini_model": "gemini-3.5-flash",
        },
    ):
        res = client.post(
            "/api/analyze/data",
            files={"data": ("sensors.csv", io.BytesIO(csv_bytes), "text/csv")},
        )
    assert res.status_code == 200
    body = res.json()
    assert body["analysisMode"] == "data-only"
    assert body["isMockData"] is False
    assert "gemini" in body["modelVersion"]
    assert body["environmentalFactors"]["temperature"]["value"] == 28.0


def test_security_headers_present():
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"
