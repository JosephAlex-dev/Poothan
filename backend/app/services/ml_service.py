import os
import logging
from typing import Optional
from app.ml.freshness_model import FreshnessPredictor
from app.ml.food_detector import FoodTypePredictor

logger = logging.getLogger(__name__)

class MLService:
    def __init__(self):
        self.predictor: Optional[FreshnessPredictor] = None
        self.food_predictor: Optional[FoodTypePredictor] = None
        self.model_loaded = False
        self.load_error = None

    def load_model(self):
        """Lazy load the models to avoid crashing the server on startup if they are missing."""
        if self.model_loaded:
            return

        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        v2_model_path = os.path.join(base_dir, "models", "freshness_model_v2.pth")
        legacy_model_path = os.path.join(base_dir, "models", "poothan_freshness_mobilenetv3_best.pth")
        
        # Prefer v2 freshness model
        model_path = v2_model_path if os.path.exists(v2_model_path) else legacy_model_path

        try:
            logger.info(f"Loading freshness model from: {model_path}")
            self.predictor = FreshnessPredictor(model_path=model_path)
            
            logger.info("Loading food type detector model...")
            self.food_predictor = FoodTypePredictor(device=self.predictor.device)
            
            self.model_loaded = True
            self.load_error = None
            logger.info(f"Both ML models loaded successfully on {self.predictor.device}")
            logger.info(f"Active food detector: {self.food_predictor.active_model_version.upper()} "
                        f"({len(self.food_predictor.categories)} classes)")
        except Exception as e:
            self.model_loaded = False
            self.load_error = str(e)
            logger.error(f"Failed to load ML models: {e}")

    def get_predictor(self) -> FreshnessPredictor:
        if not self.model_loaded:
            self.load_model()
            
        if not self.model_loaded or self.predictor is None:
            raise RuntimeError(f"Freshness Model is currently unavailable: {self.load_error}")
            
        return self.predictor

    def get_food_predictor(self) -> FoodTypePredictor:
        if not self.model_loaded:
            self.load_model()
            
        if not self.model_loaded or self.food_predictor is None:
            raise RuntimeError(f"Food detector Model is currently unavailable: {self.load_error}")
            
        return self.food_predictor

ml_service = MLService()
