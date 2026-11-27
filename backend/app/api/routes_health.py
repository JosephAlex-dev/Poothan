from fastapi import APIRouter
from app.services.ml_service import ml_service
from app.services.gemini_service import gemini_service

router = APIRouter()


@router.get("/health", tags=["Health"])
@router.get("/api/health", tags=["Health"])
async def health_check():
    """Basic health check endpoint to confirm the API is running."""
    return {
        "status": "ok",
        "service": "poothan-backend",
        "version": "0.2.0",
    }


@router.get("/ml/health", tags=["Health"])
@router.get("/api/ml/health", tags=["Health"])
async def ml_health_check():
    if not ml_service.model_loaded:
        ml_service.load_model()
    loaded = ml_service.model_loaded
    device = str(ml_service.predictor.device) if loaded and ml_service.predictor else "unknown"
    food_version = (
        ml_service.food_predictor.active_model_version.upper()
        if loaded and ml_service.food_predictor else "unknown"
    )
    num_classes = (
        len(ml_service.food_predictor.categories)
        if loaded and ml_service.food_predictor else 0
    )
    gemini_meta = gemini_service.safe_status()
    return {
        "model_loaded": loaded,
        "device": device,
        "freshness_model": "MobileNetV3-Large (v2)",
        "food_detector_version": food_version,
        "food_detector_classes": num_classes,
        "classes": ["Fresh", "Semi-fresh", "Rotten"],
        "gemini_configured": gemini_meta["configured"],
        "gemini_project_name": gemini_meta["project_name"],
        "gemini_project_number": gemini_meta["project_number"],
        "error": ml_service.load_error,
    }


@router.get("/gemini/health", tags=["Health"])
@router.get("/api/gemini/health", tags=["Health"])
async def gemini_health_check():
    """Return non-secret Gemini AI configuration & project metadata."""
    return gemini_service.safe_status()
