from fastapi import APIRouter, File, UploadFile, Form, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Optional, List
from pathlib import Path
from PIL import Image
import io
import os
import logging
import pandas as pd

from app.schemas.analysis import AnalysisResult
from app.services.image_service import inspect_image
from app.services.data_service import inspect_data_file
from app.services.analysis_service import (
    perform_real_image_analysis,
    perform_data_telemetry_analysis,
)
from app.services.arrhenius_fusion import ArrheniusFusionService
from app.services.gemini_service import gemini_service
from app.ml.metric_learning import metric_learner
from app.utils.file_validation import validate_image, validate_data_file
from app.utils.path_security import (
    MIME_TO_SAFE_EXT,
    resolve_confined_path,
    safe_filename,
    sanitize_category_name,
    sanitize_identifier,
)
from app.utils.logging import redact_secrets
from app.cv.preprocessing import ImageValidator
from app.db.database import get_db
from app.db.models import AnalysisRecord

logger = logging.getLogger("poothan_backend.analysis")
router = APIRouter()


def save_to_db(db: Session, result: AnalysisResult):
    try:
        record = AnalysisRecord(
            id=result.id,
            food_type=result.foodType,
            food_type_confidence=result.foodTypeConfidence,
            freshness_stage=result.freshnessStage,
            freshness_score=result.freshnessScore,
            confidence=result.confidence,
            analysis_mode=result.analysisMode,
            input_sources=result.inputSources,
            estimated_shelf_life_min=result.estimatedShelfLife.minDays if result.estimatedShelfLife else None,
            estimated_shelf_life_max=result.estimatedShelfLife.maxDays if result.estimatedShelfLife else None,
            result_json=result.model_dump(),
        )
        db.add(record)
        db.commit()
    except Exception as e:
        logger.warning("Failed to save analysis record to DB: %s", redact_secrets(str(e)))


@router.post("/image", response_model=AnalysisResult)
async def analyze_image(image: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Endpoint for image-only analysis with Grad-CAM++ Visual Explainability & Gemini Vision.
    """
    await validate_image(image)
    image_bytes = await image.read()
    cleaned_name = safe_filename(image.filename, fallback="upload.jpg")

    try:
        inspect_image(image_bytes, cleaned_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        result = perform_real_image_analysis(image_bytes)

        # Save image safely for continuous learning feedback loop using magic-byte extension
        magic_mime = ImageValidator.identify_magic_type(image_bytes[:16]) or "image/jpeg"
        img_ext = MIME_TO_SAFE_EXT.get(magic_mime, ".jpg")
        safe_id = sanitize_identifier(result.id, label="analysis_id")

        upload_dir = (Path(__file__).resolve().parent.parent / "uploads").resolve()
        upload_dir.mkdir(parents=True, exist_ok=True)
        img_path = resolve_confined_path(upload_dir, f"{safe_id}{img_ext}")
        img_path.write_bytes(image_bytes)

        save_to_db(db, result)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Image analysis error: %s", redact_secrets(str(e)))
        raise HTTPException(status_code=500, detail="Image analysis failed due to an internal error.")


@router.post("/data", response_model=AnalysisResult)
async def analyze_data(data: UploadFile = File(...), db: Session = Depends(get_db)):
    """
    Endpoint for data-only telemetry analysis via Arrhenius Kinetics & Gemini AI.
    """
    await validate_data_file(data)
    data_bytes = await data.read()
    cleaned_name = safe_filename(data.filename, fallback="telemetry.csv")

    data_meta = inspect_data_file(data_bytes, cleaned_name)
    result = perform_data_telemetry_analysis(data_bytes, cleaned_name, data_meta)
    save_to_db(db, result)
    return result


@router.post("/multimodal", response_model=AnalysisResult)
async def analyze_multimodal(
    image: UploadFile = File(...),
    data: Optional[UploadFile] = File(None),
    temperature: Optional[float] = Form(None),
    humidity: Optional[float] = Form(None),
    storage_days: Optional[float] = Form(None),
    db: Session = Depends(get_db),
):
    """
    Endpoint for multimodal analysis fusing Optical Vision + Gemini AI with Environmental Telemetry
    using the Arrhenius Kinetic Degradation Model.
    """
    await validate_image(image)
    image_bytes = await image.read()

    try:
        img_result = perform_real_image_analysis(image_bytes)
    except Exception as e:
        logger.error("Multimodal vision analysis failed: %s", redact_secrets(str(e)))
        raise HTTPException(status_code=500, detail="Image vision analysis failed.")

    extracted_temp = temperature
    extracted_humidity = humidity
    extracted_days = storage_days or 0.0

    if data:
        await validate_data_file(data)
        data_bytes = await data.read()
        cleaned_data_name = safe_filename(data.filename, fallback="sensor.csv")
        try:
            ext = os.path.splitext(cleaned_data_name)[1].lower()
            if ext == ".csv":
                df = pd.read_csv(io.BytesIO(data_bytes))
            elif ext in (".xlsx", ".xls"):
                df = pd.read_excel(io.BytesIO(data_bytes))
            else:
                df = None

            if df is not None and not df.empty:
                col_map = {str(c).lower(): c for c in df.columns}
                for key in ("temp", "temperature", "t_c", "t", "temp_c"):
                    if key in col_map and pd.api.types.is_numeric_dtype(df[col_map[key]]):
                        extracted_temp = float(df[col_map[key]].dropna().iloc[-1])
                        break
                for key in ("humidity", "rh", "hum", "relative_humidity"):
                    if key in col_map and pd.api.types.is_numeric_dtype(df[col_map[key]]):
                        extracted_humidity = float(df[col_map[key]].dropna().iloc[-1])
                        break
                for key in ("days", "day", "storage_days", "time_days"):
                    if key in col_map and pd.api.types.is_numeric_dtype(df[col_map[key]]):
                        extracted_days = float(df[col_map[key]].dropna().iloc[-1])
                        break
        except Exception as exc:
            logger.warning("Multimodal CSV/XLSX parse bypassed: %s", redact_secrets(str(exc)))

    multimodal_result = ArrheniusFusionService.fuse_multimodal(
        image_result=img_result,
        temp_c=extracted_temp,
        humidity_pct=extracted_humidity,
        storage_days=extracted_days,
    )

    save_to_db(db, multimodal_result)
    return multimodal_result


class GeminiInsightRequest(BaseModel):
    analysis_id: str
    question: str


@router.post("/gemini-insights")
async def get_gemini_insights(req: GeminiInsightRequest, db: Session = Depends(get_db)):
    """
    Provides Gemini AI post-harvest & food-safety guidance grounded in a stored AnalysisRecord.
    """
    try:
        safe_id = sanitize_identifier(req.analysis_id, label="analysis_id")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    cleaned_question = (req.question or "").strip()
    if not cleaned_question or len(cleaned_question) > 500:
        raise HTTPException(status_code=400, detail="Question must be between 1 and 500 characters.")

    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == safe_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Analysis record not found.")

    context = {
        "analysis_id": record.id,
        "food_type": record.food_type,
        "freshness_stage": record.freshness_stage,
        "freshness_score": record.freshness_score,
        "estimated_shelf_life_days": [record.estimated_shelf_life_min, record.estimated_shelf_life_max],
    }

    answer = gemini_service.answer_food_question(context, cleaned_question)
    if not answer:
        raise HTTPException(status_code=503, detail="Gemini AI assistant is temporarily unavailable.")
    return answer


@router.get("/history")
async def get_analysis_history(limit: int = 30, db: Session = Depends(get_db)):
    """Return recent saved analysis summaries from SQLite."""
    bounded = max(1, min(100, limit))
    records = db.query(AnalysisRecord).order_by(AnalysisRecord.timestamp.desc()).limit(bounded).all()
    return [
        {
            "id": r.id,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            "foodType": r.food_type,
            "freshnessStage": r.freshness_stage,
            "freshnessScore": r.freshness_score,
            "confidence": r.confidence,
            "analysisMode": r.analysis_mode,
            "estimatedShelfLife": (
                {
                    "minDays": r.estimated_shelf_life_min,
                    "maxDays": r.estimated_shelf_life_max,
                    "unit": "days",
                    "isEstimate": True,
                }
                if r.estimated_shelf_life_min is not None and r.estimated_shelf_life_max is not None
                else None
            ),
        }
        for r in records
    ]


@router.get("/history/{analysis_id}")
async def get_analysis_record(analysis_id: str, db: Session = Depends(get_db)):
    """Retrieve a stored full analysis result by ID."""
    try:
        safe_id = sanitize_identifier(analysis_id, label="analysis_id")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    record = db.query(AnalysisRecord).filter(AnalysisRecord.id == safe_id).first()
    if not record or not record.result_json:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return record.result_json


@router.get("/produce/registry")
async def get_produce_registry():
    """Open-Set Metric Learning: Returns all enrolled produce categories in the database."""
    return metric_learner.list_categories()


@router.post("/produce/register")
async def register_custom_produce(
    name: str = Form(...),
    files: List[UploadFile] = File(...),
):
    """
    Open-Set Metric Learning: Dynamically enrolls a new produce category
    into the vector embedding registry without retraining neural network weights.
    """
    try:
        safe_name = sanitize_category_name(name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not files:
        raise HTTPException(status_code=400, detail="At least one reference image is required.")

    pil_images = []
    for f in files[:20]:
        await validate_image(f)
        b = await f.read()
        pil_images.append(Image.open(io.BytesIO(b)).convert("RGB"))

    try:
        return metric_learner.register_custom_produce(safe_name, pil_images)
    except Exception as e:
        logger.error("Custom produce registration failed: %s", redact_secrets(str(e)))
        raise HTTPException(status_code=500, detail="Failed to register custom produce category.")
