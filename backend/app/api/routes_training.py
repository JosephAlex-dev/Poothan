from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel

from app.services.gemini_service import gemini_service
from app.utils.logging import redact_secrets
from app.utils.path_security import resolve_confined_path, verify_admin_passcode

logger = logging.getLogger("poothan_backend.training")
router = APIRouter()

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
PROJECT_ROOT = BACKEND_DIR.parent.resolve()
REPORT_PATH = (BACKEND_DIR / "ml_reports" / "gemini_curation_report.json").resolve()
SFT_PATH = (BACKEND_DIR / "ml_reports" / "gemini_sft_dataset.jsonl").resolve()


class CurateTriggerRequest(BaseModel):
    dataset_subpath: str = "dataset/train"
    limit: int = 10
    export_sft: bool = True
    admin_code: Optional[str] = None


@router.get("/status")
async def get_training_status():
    """Return non-secret Gemini training & curation status."""
    train_root = (PROJECT_ROOT / "dataset" / "train").resolve()
    pending_count = 0
    if train_root.is_dir():
        for p in train_root.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                pending_count += 1

    latest_report = None
    if REPORT_PATH.is_file():
        try:
            raw = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
            latest_report = {
                "generated_at": raw.get("generated_at"),
                "total_inspected": raw.get("total_inspected"),
                "verified_count": raw.get("verified_count"),
                "flagged_count": raw.get("flagged_count"),
            }
        except Exception:
            latest_report = None

    return {
        "gemini": gemini_service.safe_status(),
        "correction_dataset_images": pending_count,
        "sft_dataset_ready": SFT_PATH.is_file(),
        "latest_curation_report": latest_report,
    }


@router.post("/curate-corrections")
async def trigger_gemini_curation(
    req: CurateTriggerRequest,
    x_admin_code: Optional[str] = Header(default=None),
):
    """
    Admin-protected endpoint to run Gemini Vision Teacher curation & SFT JSONL export
    on a strictly confined project dataset directory.
    """
    if not verify_admin_passcode(x_admin_code or req.admin_code):
        raise HTTPException(status_code=403, detail="Admin authorization required for training curation.")

    try:
        dataset_dir = resolve_confined_path(PROJECT_ROOT, req.dataset_subpath)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    bounded_limit = max(1, min(25, int(req.limit)))
    try:
        from scripts.gemini_train_pipeline import curate_with_gemini, export_gemini_sft_jsonl

        curation_rep = curate_with_gemini(dataset_dir, limit=bounded_limit)
        sft_rep = export_gemini_sft_jsonl(dataset_dir, limit=bounded_limit) if req.export_sft else None
        return {
            "status": "completed",
            "total_inspected": curation_rep["total_inspected"],
            "verified_count": curation_rep["verified_count"],
            "flagged_count": curation_rep["flagged_count"],
            "sft_export": sft_rep,
        }
    except Exception as exc:
        logger.error("Gemini curation failed: %s", redact_secrets(str(exc)))
        raise HTTPException(status_code=500, detail="Gemini training curation failed.")
