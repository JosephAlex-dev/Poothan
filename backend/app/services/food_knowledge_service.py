import os
import json
import logging
from typing import Dict, Any, Optional, List, Tuple

logger = logging.getLogger(__name__)

class FoodKnowledgeService:
    """
    Expert Food Science & Post-Harvest Knowledge Engine.
    Provides domain-specific knowledge across 20 agricultural produce items:
    - Botanical classification & ethylene ripening behavior (climacteric vs non-climacteric)
    - Morphological identification & visual differentiation for confusable pairs
    - Quality degradation stage mapping (Unripe -> Ripe -> Overmature -> Spoiled)
    - Physiological storage constraints (chilling injury thresholds, humidity, ventilation)
    """

    _KNOWLEDGE_CACHE: Optional[Dict[str, Any]] = None

    @classmethod
    def _load_data(cls) -> Dict[str, Any]:
        if cls._KNOWLEDGE_CACHE is None:
            json_path = os.path.join(os.path.dirname(__file__), "food_knowledge.json")
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    cls._KNOWLEDGE_CACHE = json.load(f)
            except Exception as e:
                logger.error(f"Failed to load food_knowledge.json: {e}")
                cls._KNOWLEDGE_CACHE = {"general": {}, "foods": {}}
        return cls._KNOWLEDGE_CACHE

    @classmethod
    def normalize_food_name(cls, food_name: str) -> str:
        if not food_name:
            return "general"
        name = food_name.lower().strip().replace(" ", "_").replace("-", "_")
        aliases = {
            "bellpepper": "bell_pepper",
            "bittergourd": "bitter_gourd",
            "capciscum": "capsicum",
            "chilepepper": "chile_pepper",
            "chili_pepper": "chile_pepper",
            "chili": "chile_pepper",
            "okara": "okra",
            "cocoabean": "cocoa_bean",
            "cocoa": "cocoa_bean",
            "dry_fig": "fig"
        }
        return aliases.get(name, name)

    @classmethod
    def get_food_knowledge(cls, food_name: str) -> Optional[Dict[str, Any]]:
        data = cls._load_data()
        key = cls.normalize_food_name(food_name)
        return data.get("foods", {}).get(key)

    @classmethod
    def is_climacteric(cls, food_name: str) -> bool:
        """
        Returns True if produce produces ethylene and continues ripening post-harvest
        (Apple, Banana, Mango, Tomato, Fig, etc.).
        """
        info = cls.get_food_knowledge(food_name)
        if not info:
            return False
        eth_desc = info.get("ethylene_behaviour", "").lower()
        return "climacteric" in eth_desc and "not climacteric" not in eth_desc

    @classmethod
    def check_chilling_injury(cls, food_name: str, temp_c: float) -> Tuple[bool, str]:
        """
        Detects cold storage temperatures that induce physiological chilling injury
        (sub-surface tissue discoloration that resembles rot but is non-microbial).
        """
        key = cls.normalize_food_name(food_name)
        
        # Tropical & sub-tropical crops damaged by household refrigeration (< 12°C or < 8°C)
        chilling_limits = {
            "banana": (12.0, "Bananas suffer chilling injury below 12°C: peel turns dull smoky-grey/brown due to polyphenol oxidase activation, but internal pulp remains edible."),
            "cucumber": (8.0, "Cucumbers suffer water-soaking and pitting when refrigerated below 8°C."),
            "tomato": (10.0, "Unripe or ripe tomatoes lose aromatic volatiles and suffer mealiness below 10°C."),
            "bell_pepper": (7.0, "Peppers develop sheet pitting and calyx browning below 7°C."),
            "capsicum": (7.0, "Capsicum develops sunken surface pits below 7°C."),
            "bitter_gourd": (10.0, "Bitter gourd turns watery and yellow below 10°C."),
            "okra": (7.0, "Okra pods develop discoloration and surface decay below 7°C.")
        }
        
        if key in chilling_limits:
            threshold, note = chilling_limits[key]
            if temp_c < threshold:
                return True, note
                
        return False, ""

    @classmethod
    def get_confusable_advice(cls, top_food: str, runner_up: Optional[str] = None) -> Optional[str]:
        """
        Returns visual discrimination advice if the top candidates form a known confusable pair.
        """
        info = cls.get_food_knowledge(top_food)
        if not info:
            return None
            
        confusables = [c.lower() for c in info.get("can_be_confused_with", [])]
        image_tip = info.get("image_tips", "")
        
        if runner_up:
            r_norm = runner_up.lower()
            for c in confusables:
                if r_norm in c or c in r_norm:
                    return f"Confusable Pair Verification ({top_food} vs {runner_up}): {image_tip}"
                    
        return f"Botanical Identification Tip: {image_tip}" if image_tip else None

    @classmethod
    def get_quality_stage_details(cls, food_name: str, stage_pred: str) -> str:
        """
        Returns textual description of the expected appearance for that stage.
        """
        info = cls.get_food_knowledge(food_name)
        if not info:
            return ""
            
        stages = info.get("quality_stages", [])
        stage_lower = stage_pred.lower()
        
        for name, desc in stages:
            if stage_lower in name.lower() or name.lower() in stage_lower:
                return f"{name}: {desc}"
                
        return ""

    @classmethod
    def get_scientific_storage_recommendation(
        cls, 
        food_name: str, 
        freshness_stage: str, 
        temp_c: Optional[float] = None,
        ethylene_ppm: Optional[float] = None
    ) -> str:
        """
        Builds actionable, post-harvest recommendations based on biological controls.
        """
        info = cls.get_food_knowledge(food_name)
        if not info:
            return "Store in clean, dry conditions with adequate air circulation."
            
        controls = info.get("what_controls_shelf_life", [])
        eth_climacteric = cls.is_climacteric(food_name)
        
        notes = []
        
        # Check chilling injury if temperature provided
        if temp_c is not None:
            is_chilled, chill_note = cls.check_chilling_injury(food_name, temp_c)
            if is_chilled:
                notes.append(chill_note)
                
        # Ethylene management
        if eth_climacteric:
            notes.append("Climacteric produce: Generates ethylene gas. Keep separate from leafy greens, cucumbers, and carrots to prevent premature yellowing.")
        else:
            notes.append("Non-climacteric produce: Does not continue ripening after harvest. Consume within harvest quality window.")
            
        if controls:
            notes.append(f"Primary shelf life factors: {'; '.join(controls[:2])}.")
            
        return " ".join(notes)
