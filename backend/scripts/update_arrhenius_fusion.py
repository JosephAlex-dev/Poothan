import os

path = r"D:\Joseph s Files\Research\POOTHAN — See Freshness. Predict Shelf Life\backend\app\services\arrhenius_fusion.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

target = '''    @classmethod
    def calculate_kinetic_multiplier(
        cls, 
        temp_c: float, 
        humidity_pct: Optional[float] = None, 
        ethylene_ppm: Optional[float] = None
    ) -> Tuple[float, float, float, float]:
        """
        Calculates Arrhenius rate multipliers:
        Returns (k_total, k_temp, k_humidity, k_ethylene)
        """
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

        # Ethylene gas catalytic acceleration (triggers climacteric ripening)
        k_ethylene = 1.0
        if ethylene_ppm is not None and ethylene_ppm > 0.0:
            k_ethylene = 1.0 + min(1.5, ethylene_ppm * 0.15)

        k_total = max(0.15, k_temp * k_humidity * k_ethylene)
        return k_total, k_temp, k_humidity, k_ethylene'''

replacement = '''    @classmethod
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
        return k_total, k_temp, k_humidity, k_ethylene'''

target_fuse = '''        k_total, k_temp, k_rh, k_eth = cls.calculate_kinetic_multiplier(
            effective_temp, effective_rh, ethylene_ppm
        )'''

replacement_fuse = '''        from app.services.food_knowledge_service import FoodKnowledgeService

        k_total, k_temp, k_rh, k_eth = cls.calculate_kinetic_multiplier(
            effective_temp, effective_rh, ethylene_ppm, food_name=image_result.foodType
        )'''

target_factors = '''        factors.append(PredictionFactor(
            name="Environmental Preservation Index",
            value="Optimal" if k_total <= 0.6 else ("Normal" if k_total <= 1.3 else "Accelerated Spoilage"),
            status="positive" if k_total <= 0.6 else ("neutral" if k_total <= 1.3 else "negative"),
            note=f"Storage at {effective_temp}°C yields {adj_min}–{adj_max} days remaining"
        ))'''

replacement_factors = '''        factors.append(PredictionFactor(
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
            ))'''

assert target in content, "target not found in arrhenius_fusion.py"
assert target_fuse in content, "target_fuse not found in arrhenius_fusion.py"
assert target_factors in content, "target_factors not found in arrhenius_fusion.py"

content = content.replace(target, replacement)
content = content.replace(target_fuse, replacement_fuse)
content = content.replace(target_factors, replacement_factors)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: arrhenius_fusion.py successfully upgraded with Food Knowledge!")
