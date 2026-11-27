import numpy as np
from typing import Dict, Any, Optional, Tuple, List
from app.schemas.analysis import (
    AnalysisResult, 
    ShelfLifeEstimate, 
    EnvironmentalFactors, 
    FactorValueUnit, 
    PredictionFactor
)

class ArrheniusFusionService:
    """
    Multimodal Biochemical Kinetics Engine.
    Combines optical CNN visual representations with environmental storage sensors
    using the Arrhenius Reaction Rate Equation to model non-linear shelf-life degradation:
    
        k(T) = k_ref * exp[ (E_a / R) * ( 1/T_ref - 1/T_storage ) ]
    """

    # Kinetic constants
    T_REF_KELVIN = 293.15    # 20.0 °C standard reference baseline
    GAS_CONSTANT_R = 8.314    # Universal Gas Constant J / (mol * K)
    ACTIVATION_ENERGY_EA = 60000.0  # ~60 kJ/mol typical produce respiration energy

    @classmethod
    def calculate_kinetic_multiplier(
        cls, 
        temp_c: float, 
        humidity_pct: Optional[float] = None, 
        ethylene_ppm: Optional[float] = None,
        food_name: Optional[str] = None
    ) -> Tuple[float, float, float, float]:
        """
        Calculates Arrhenius rate multipliers grounded in botanical food knowledge:
        Climacteric fruit (Apple, Banana, Mango, Tomato) have heightened ethylene sensitivity.
        Non-climacteric fruit (Grape, Orange, Strawberry) are insulated from ethylene-induced ripening.
        Returns (k_total, k_temp, k_humidity, k_ethylene)
        """
        from app.services.food_knowledge_service import FoodKnowledgeService

        t_kelvin = max(260.0, temp_c + 273.15)
        # Arrhenius temperature multiplier
        k_temp = float(np.exp((cls.ACTIVATION_ENERGY_EA / cls.GAS_CONSTANT_R) * 
                              (1.0 / cls.T_REF_KELVIN - 1.0 / t_kelvin)))

        # Humidity acceleration
        k_humidity = 1.0
        if humidity_pct is not None:
            if humidity_pct > 88.0:
                # Excess condensation fosters fungal mycelial colonies
                k_humidity = 1.0 + 0.6 * ((humidity_pct - 88.0) / 12.0)
            elif humidity_pct < 55.0:
                # Low moisture causes transpiration wilting and water loss
                k_humidity = 1.0 + 0.35 * ((55.0 - humidity_pct) / 55.0)

        # Ethylene gas catalytic acceleration scaled by climacteric behavior
        k_ethylene = 1.0
        if ethylene_ppm is not None and ethylene_ppm > 0.0:
            is_clim = FoodKnowledgeService.is_climacteric(food_name) if food_name else True
            sensitivity = 0.20 if is_clim else 0.05
            k_ethylene = 1.0 + min(2.0, ethylene_ppm * sensitivity)

        k_total = max(0.15, k_temp * k_humidity * k_ethylene)
        return k_total, k_temp, k_humidity, k_ethylene

    @classmethod
    def classify_environment(cls, temp_c: float) -> str:
        if temp_c <= 4.0:
            return "Commercial Cold Chain / Refrigerated (Maximum Preservation)"
        elif temp_c <= 12.0:
            return "Chilled Cellar / Controlled Atmosphere"
        elif temp_c <= 24.0:
            return "Ambient Room Temperature"
        else:
            return "High Thermal Stress / Accelerated Spoilage Zone"

    @classmethod
    def fuse_multimodal(
        cls,
        image_result: AnalysisResult,
        temp_c: Optional[float] = None,
        humidity_pct: Optional[float] = None,
        storage_days: Optional[float] = 0.0,
        ethylene_ppm: Optional[float] = 0.0,
        sensor_metadata: Optional[Dict[str, Any]] = None
    ) -> AnalysisResult:
        """
        Fuses vision prediction with environmental sensor telemetry.
        Adjusts remaining shelf life and factors via Arrhenius kinetics.
        """
        # Default ambient conditions if unspecified
        effective_temp = temp_c if temp_c is not None else 20.0
        effective_rh = humidity_pct if humidity_pct is not None else 65.0
        effective_days = storage_days if storage_days is not None else 0.0

        from app.services.food_knowledge_service import FoodKnowledgeService

        k_total, k_temp, k_rh, k_eth = cls.calculate_kinetic_multiplier(
            effective_temp, effective_rh, ethylene_ppm, food_name=image_result.foodType
        )

        env_desc = cls.classify_environment(effective_temp)

        # Baseline visual shelf life from image classifier
        base_min = image_result.estimatedShelfLife.minDays if image_result.estimatedShelfLife else 5
        base_max = image_result.estimatedShelfLife.maxDays if image_result.estimatedShelfLife else 8

        # If food was already rotten or adulterated, shelf life remains 0 regardless of cooling
        if image_result.freshnessStage in ['spoiled', 'unknown']:
            adj_min, adj_max = 0, 0
        else:
            # Scale baseline days inversely with degradation rate
            adj_min = max(0, int(round((base_min / k_total) - effective_days)))
            adj_max = max(adj_min, int(round((base_max / k_total) - effective_days)))

        # Build environmental telemetry schema
        env_factors = EnvironmentalFactors(
            temperature=FactorValueUnit(value=effective_temp, unit="C", note=env_desc),
            humidity=FactorValueUnit(value=effective_rh, unit="%", note="Optimal range: 60%–85% RH"),
            storageDuration=FactorValueUnit(value=effective_days, unit="days", note="Logged post-harvest duration"),
            storageEnvironment=env_desc
        )

        # Multimodal kinetic factors
        factors = list(image_result.predictedFactors or [])
        factors.append(PredictionFactor(
            name="Arrhenius Rate Multiplier",
            value=f"{k_total:.2f}x",
            status="positive" if k_total < 1.0 else ("neutral" if k_total < 1.8 else "negative"),
            note=f"Degradation rate relative to 20°C baseline (Thermal factor: {k_temp:.2f}x)"
        ))
        factors.append(PredictionFactor(
            name="Environmental Preservation Index",
            value="Optimal" if k_total <= 0.6 else ("Normal" if k_total <= 1.3 else "Accelerated Spoilage"),
            status="positive" if k_total <= 0.6 else ("neutral" if k_total <= 1.3 else "negative"),
            note=f"Storage at {effective_temp}°C yields {adj_min}–{adj_max} days remaining"
        ))

        # Check for Chilling Injury (physiological cold damage)
        is_chilled, chill_note = FoodKnowledgeService.check_chilling_injury(image_result.foodType, effective_temp)
        if is_chilled:
            factors.append(PredictionFactor(
                name="Chilling Injury Alert",
                value="Cold Stress Detected",
                status="negative",
                note=chill_note
            ))

        # Build detailed multimodal explanation
        explanation_note = (
            f"Multimodal Fusion: Optical CNN features were combined with ambient sensor telemetry "
            f"({effective_temp}°C, {effective_rh}% RH). Under the Arrhenius reaction rate model, "
            f"degradation is running at {k_total:.2f}x normal velocity, yielding a calibrated shelf life of "
            f"{adj_min} to {adj_max} days."
        )

        # Create updated multimodal result
        result_dict = image_result.model_dump()
        result_dict["analysisMode"] = "multimodal"
        result_dict["inputSources"] = ["image", "data"]
        result_dict["environmentalFactors"] = env_factors
        result_dict["estimatedShelfLife"] = ShelfLifeEstimate(minDays=adj_min, maxDays=adj_max, unit="days")
        result_dict["predictedFactors"] = factors
        result_dict["summaryExplanation"] = f"{image_result.summaryExplanation} Arrhenius kinetics: {adj_min}–{adj_max} days remaining at {effective_temp}°C."
        result_dict["detailedExplanation"] = f"{image_result.detailedExplanation}\n\n{explanation_note}"
        
        return AnalysisResult(**result_dict)
