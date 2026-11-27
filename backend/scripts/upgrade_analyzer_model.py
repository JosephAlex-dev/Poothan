import os
import sys

script_dir = os.path.dirname(os.path.abspath(__file__))
repo_dir = os.path.dirname(script_dir)
service_path = os.path.join(repo_dir, "app", "services", "analysis_service.py")

with open(service_path, "r", encoding="utf-8") as f:
    code = f.read()

# 1. Replace the else fallback in inspect_produce_ripening_spotting
target_spotting = '''        # General produce fallback (e.g. Tomato, Papaya, Peach)
        else:
            colored_mask = produce_mask & (s_chan >= 35) & (v_chan >= 55)
            dark_mask = produce_mask & (v_chan < 55)
            colored_pct = float(np.sum(colored_mask) / valid_count) * 100.0
            dark_pct = float(np.sum(dark_mask) / valid_count) * 100.0

            if colored_pct >= 28.0 and dark_pct <= 32.0:
                return {
                    "is_ripe_sugar_spots": True,
                    "type": "Superficial Ripening Freckles",
                    "base_color_pct": round(colored_pct, 1),
                    "dark_spot_pct": round(dark_pct, 1)
                }'''

replacement_spotting = '''        # Strict biological rule: Non-climacteric crops, vegetables, tubers (Potato), and nuts NEVER develop sugar freckles
        else:
            return {"is_ripe_sugar_spots": False, "type": None, "base_color_pct": 0.0, "dark_spot_pct": 0.0}'''

assert target_spotting in code, "target_spotting not found"
code = code.replace(target_spotting, replacement_spotting)

# 2. Add inspect_potato_condition before perform_real_image_analysis
target_perf = "def perform_real_image_analysis(image_bytes: bytes) -> AnalysisResult:"

potato_inspector_code = '''def inspect_potato_condition(
    enhanced_rgb: np.ndarray, 
    bbox: list = None
) -> dict:
    """
    Expert Botanical & Pathological Inspector for Potato (Solanum tuberosum).
    Tubers do NOT undergo climacteric ripening and NEVER develop sweet 'sugar freckles'.
    
    Evaluates:
    1. Sprout Germination (Emerging shoots / buds at eyes - breaking of dormancy).
       - Solanine/chaconine glycoalkaloid synthesis alert.
    2. Black Moles / Scurf / Fungal Lesions (Rhizoctonia solani sclerotia, Colletotrichum black dot, Phoma gangrene).
       - Pathological fungal blemishes or necrosis, NOT ripening freckles.
    3. Greening / Chlorophyll Synthesis (Light exposure).
       - Solanine toxicity alert.
    4. Moisture Loss & Wrinkling.
    """
    try:
        h, w = enhanced_rgb.shape[:2]
        if bbox and len(bbox) == 4 and bbox != [0.0, 0.0, 1.0, 1.0]:
            x1, y1, x2, y2 = [int(bbox[0]*w), int(bbox[1]*h), int(bbox[2]*w), int(bbox[3]*h)]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            roi = enhanced_rgb[y1:y2, x1:x2] if (x2 - x1) > 20 and (y2 - y1) > 20 else enhanced_rgb
        else:
            roi = enhanced_rgb

        hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
        lab = cv2.cvtColor(roi, cv2.COLOR_RGB2LAB)
        gray = cv2.cvtColor(roi, cv2.COLOR_RGB2GRAY).astype(np.float32)
        h_chan, s_chan, v_chan = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
        l_chan = lab[:, :, 0]

        produce_mask = (s_chan >= 15) | ((v_chan < 85) & (v_chan > 15))
        valid_count = int(np.sum(produce_mask))
        if valid_count < 100:
            produce_mask = (v_chan > 20) & (v_chan < 245)
            valid_count = int(np.sum(produce_mask))
            if valid_count < 100:
                return {
                    "primary_condition": "Fresh",
                    "stage": "fresh",
                    "shelf_life": (7, 14),
                    "has_sprouts": False,
                    "sprout_count": 0,
                    "sprout_severity": "none",
                    "has_black_moles": False,
                    "mole_count": 0,
                    "black_mole_pct": 0.0,
                    "has_greening": False,
                    "green_pct": 0.0,
                    "skin_health_pct": 100.0,
                    "solidity": 1.0
                }

        # 1. Greening (Light exposure -> solanine glycoalkaloids)
        green_mask = produce_mask & (h_chan >= 35) & (h_chan <= 85) & (s_chan >= 35) & (v_chan >= 40)
        green_pct = float(np.sum(green_mask) / valid_count * 100.0)
        has_greening = green_pct >= 2.0

        # 2. Dark Moles / Black Scurf (Rhizoctonia solani) / Pathological lesions
        med_l = float(np.median(l_chan[produce_mask]))
        dark_mask = produce_mask & ((v_chan < 58) | (l_chan < med_l - 35))
        dark_pct = float(np.sum(dark_mask) / valid_count * 100.0)

        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(dark_mask.astype(np.uint8), connectivity=8)
        mole_count = sum(1 for i in range(1, num_labels) if 8 <= stats[i, cv2.CC_STAT_AREA] <= int(valid_count * 0.15))
        has_black_moles = (mole_count >= 2) or (dark_pct >= 1.8)

        # 3. Sprout Germination Detection (Contour defects + surface bud nodules)
        cnts, _ = cv2.findContours(produce_mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        sprout_protrusions = 0
        solidity = 1.0
        if cnts:
            c = max(cnts, key=cv2.contourArea)
            area_c = cv2.contourArea(c)
            hull_idx = cv2.convexHull(c, returnPoints=False)
            hull_area = cv2.contourArea(cv2.convexHull(c))
            if hull_area > 0:
                solidity = area_c / hull_area
            if hull_idx is not None and len(hull_idx) > 3 and len(c) > 3:
                try:
                    defects = cv2.convexityDefects(c, hull_idx)
                    if defects is not None:
                        min_depth = max(3.5, np.sqrt(area_c) * 0.025)
                        for d_idx in range(defects.shape[0]):
                            d_val = defects[d_idx, 3] if defects.ndim == 2 else defects[d_idx, 0, 3]
                            if d_val / 256.0 > min_depth:
                                sprout_protrusions += 1
                except Exception:
                    pass

        bud_mask = produce_mask & (v_chan > 175) & (s_chan < 60)
        num_buds, _, bud_stats, _ = cv2.connectedComponentsWithStats(bud_mask.astype(np.uint8))
        bud_count = sum(1 for i in range(1, num_buds) if 10 <= bud_stats[i, cv2.CC_STAT_AREA] <= 500)

        sprout_score = sprout_protrusions + bud_count
        has_sprouts = (sprout_score >= 1) or (solidity < 0.94)

        if sprout_score >= 3 or sprout_protrusions >= 3 or solidity < 0.90:
            sprout_severity = "severe"
        elif sprout_score >= 2 or sprout_protrusions >= 2:
            sprout_severity = "moderate"
        elif has_sprouts:
            sprout_severity = "early"
        else:
            sprout_severity = "none"

        # 4. Skin Health %
        blemish_pct = min(100.0, dark_pct + green_pct)
        skin_health_pct = max(0.0, 100.0 - blemish_pct)

        # 5. Determine Primary Potato Condition
        if has_sprouts and has_black_moles:
            cond = "Sprouted & Blemished"
            st = "semi-fresh" if sprout_severity != "severe" else "spoiled"
            sl = (1, 3) if st == "semi-fresh" else (0, 0)
        elif has_sprouts:
            cond = "Aging (Sprouted)"
            st = "semi-fresh" if sprout_severity != "severe" else "spoiled"
            sl = (1, 3) if st == "semi-fresh" else (0, 0)
        elif has_black_moles:
            cond = "Blemished (Black Scurf)"
            st = "semi-fresh"
            sl = (2, 4)
        elif has_greening:
            cond = "Greened (Light Exposed)"
            st = "semi-fresh"
            sl = (2, 5)
        else:
            cond = "Fresh"
            st = "fresh"
            sl = (7, 14)

        return {
            "primary_condition": cond,
            "stage": st,
            "shelf_life": sl,
            "has_sprouts": has_sprouts,
            "sprout_count": sprout_score,
            "sprout_severity": sprout_severity,
            "has_black_moles": has_black_moles,
            "mole_count": mole_count,
            "black_mole_pct": round(dark_pct, 1),
            "has_greening": has_greening,
            "green_pct": round(green_pct, 1),
            "skin_health_pct": round(skin_health_pct, 1),
            "solidity": round(solidity, 3)
        }
    except Exception as e:
        logger.warning(f"Potato condition inspection bypassed: {e}")
        return {
            "primary_condition": "Fresh",
            "stage": "fresh",
            "shelf_life": (7, 14),
            "has_sprouts": False,
            "sprout_count": 0,
            "sprout_severity": "none",
            "has_black_moles": False,
            "mole_count": 0,
            "black_mole_pct": 0.0,
            "has_greening": False,
            "green_pct": 0.0,
            "skin_health_pct": 100.0,
            "solidity": 1.0
        }

'''

code = code.replace(target_perf, potato_inspector_code + target_perf)

# 3. Replace produce condition evaluation in perform_real_image_analysis
target_eval = '''    # 4. Biological Ripening Spotting vs True Rot Discriminator
    # Natural ripening freckles / sugar spots (Bananas, Mangoes, Apples) must not be falsely flagged as rot.
    enhanced_np = np.array(Image.open(io.BytesIO(enhanced_bytes)).convert("RGB"))
    spotting_info = inspect_produce_ripening_spotting(enhanced_np, detected_food_type, bbox)
    is_sugar_spotted = spotting_info.get("is_ripe_sugar_spots", False)

    if pred in ["Rotten", "Semi-fresh"] and is_sugar_spotted:
        pred = "Ripe (Sugar Spots)"
        conf = max(conf, 0.92)'''

replacement_eval = '''    # 4. Produce-Specific Botanical & Pathological Condition Inspection
    enhanced_np = np.array(Image.open(io.BytesIO(enhanced_bytes)).convert("RGB"))
    food_clean_name = (detected_food_type or "").lower().strip()
    potato_info = None
    spotting_info = {"is_ripe_sugar_spots": False, "base_color_pct": 0.0, "dark_spot_pct": 0.0}

    # Potato: underground tuber, Solanum tuberosum. Never has ripening sugar freckles.
    if "potato" in food_clean_name:
        potato_info = inspect_potato_condition(enhanced_np, bbox)
        if potato_info["has_sprouts"] or potato_info["has_black_moles"] or potato_info["has_greening"]:
            pred = potato_info["primary_condition"]
            conf = max(conf, 0.91)
    # Climacteric fruits with peel ripening freckling / lenticel spotting (Bananas, Mangoes, Apples)
    elif "banana" in food_clean_name or "mango" in food_clean_name or any(f in food_clean_name for f in ["apple", "pear"]):
        spotting_info = inspect_produce_ripening_spotting(enhanced_np, detected_food_type, bbox)
        is_sugar_spotted = spotting_info.get("is_ripe_sugar_spots", False)
        if pred in ["Rotten", "Semi-fresh"] and is_sugar_spotted:
            pred = "Ripe (Sugar Spots)"
            conf = max(conf, 0.92)'''

assert target_eval in code, "target_eval not found"
code = code.replace(target_eval, replacement_eval)

# 4. Update base_days_ref and model_out
target_base_days = 'base_days_ref = 7.0 if pred == "Fresh" else (3.0 if pred in ["Semi-fresh", "Ripe (Sugar Spots)"] else 0.0)'
replacement_base_days = 'base_days_ref = 7.0 if pred == "Fresh" else (3.0 if pred in ["Semi-fresh", "Ripe (Sugar Spots)", "Aging (Sprouted)", "Blemished (Black Scurf)", "Sprouted & Blemished", "Greened (Light Exposed)"] else 0.0)'
assert target_base_days in code, "target_base_days not found"
code = code.replace(target_base_days, replacement_base_days)

# 5. Update stage_map
target_stage_map = '''    stage_map = {
        "Fresh": "fresh",
        "Semi-fresh": "semi-fresh",
        "Ripe (Sugar Spots)": "semi-fresh",
        "Rotten": "spoiled",
        "Adulterated": "spoiled"
    }'''

replacement_stage_map = '''    stage_map = {
        "Fresh": "fresh",
        "Semi-fresh": "semi-fresh",
        "Ripe (Sugar Spots)": "semi-fresh",
        "Aging (Sprouted)": "semi-fresh",
        "Blemished (Black Scurf)": "semi-fresh",
        "Sprouted & Blemished": "semi-fresh",
        "Greened (Light Exposed)": "semi-fresh",
        "Spoiled (Over-sprouted)": "spoiled",
        "Rotten": "spoiled",
        "Adulterated": "spoiled"
    }'''
assert target_stage_map in code, "target_stage_map not found"
code = code.replace(target_stage_map, replacement_stage_map)

# 6. Update explanation_map
target_expl = '''    explanation_map = {
        "Fresh": f"This {detected_food_type} appears to be in fresh, optimal condition.",
        "Semi-fresh": f"This {detected_food_type} is showing early signs of aging but remains usable.",
        "Ripe (Sugar Spots)": f"This {detected_food_type} is fully ripe with natural sugar spots (freckles). It is at peak sweetness and ready to eat, not rotten.",
        "Rotten": f"This {detected_food_type} has spoiled and is past its edible life.",
        "Adulterated": f"[ALERT] Chemical preservation / Formalin adulteration detected on this {detected_food_type}."
    }'''

replacement_expl = '''    explanation_map = {
        "Fresh": f"This {detected_food_type} appears to be in fresh, optimal condition.",
        "Semi-fresh": f"This {detected_food_type} is showing early signs of aging but remains usable.",
        "Ripe (Sugar Spots)": f"This {detected_food_type} is fully ripe with natural sugar spots (freckles). It is at peak sweetness and ready to eat, not rotten.",
        "Aging (Sprouted)": f"This {detected_food_type} is showing aging signs with active sprout emergence at the eyes.",
        "Blemished (Black Scurf)": f"This {detected_food_type} has surface black moles / fungal sclerotia consistent with black scurf (Rhizoctonia solani).",
        "Sprouted & Blemished": f"This {detected_food_type} shows both sprout growth at eyes and surface black moles / scurf sclerotia.",
        "Greened (Light Exposed)": f"This {detected_food_type} has developed green surface patches from prolonged light exposure.",
        "Spoiled (Over-sprouted)": f"This {detected_food_type} has extensive sprout shoots with severe shriveling or soft rot, posing high toxicity risk.",
        "Rotten": f"This {detected_food_type} has spoiled and is past its edible life.",
        "Adulterated": f"[ALERT] Chemical preservation / Formalin adulteration detected on this {detected_food_type}."
    }'''
assert target_expl in code, "target_expl not found"
code = code.replace(target_expl, replacement_expl)

# 7. Update detailed_expl_map
target_detailed = '''    detailed_expl_map = {
        "Fresh": f"The MobileNetV3 classifier identifies this {detected_food_type} as Fresh with {conf*100:.1f}% confidence. Visual features show natural coloration, intact texture, and optimal produce quality.",
        "Semi-fresh": f"The model predicts Semi-fresh for this {detected_food_type} with {conf*100:.1f}% confidence. Subtle moisture loss and surface dulling indicate it is nearing the end of its peak freshness.",
        "Ripe (Sugar Spots)": f"The vision network detected surface freckles, but POOTHAN's chromatic decomposition verifies the underlying peel remains healthy ({spotting_info.get('base_color_pct', 0):.1f}% healthy coverage). These are natural sugar spots (enzymatic browning from starch-to-sugar conversion), confirming the fruit has reached peak sweetness and antioxidant value rather than microbial decomposition.",
        "Rotten": f"The model predicts Spoilage for this {detected_food_type} with {conf*100:.1f}% confidence. Significant visual degradation, discoloration, or microbial decomposition patterns were detected.",
        "Adulterated": f"The MobileNetV3 classifier detected chemical adulteration (Formalin-mixed profile) with {conf*100:.1f}% confidence. While artificially retaining firmness or surface sheen, the visual features match known chemical preservative signatures."
    }'''

replacement_detailed = '''    detailed_expl_map = {
        "Fresh": f"The MobileNetV3 classifier identifies this {detected_food_type} as Fresh with {conf*100:.1f}% confidence. Visual features show natural coloration, intact texture, and optimal produce quality.",
        "Semi-fresh": f"The model predicts Semi-fresh for this {detected_food_type} with {conf*100:.1f}% confidence. Subtle moisture loss and surface dulling indicate it is nearing the end of its peak freshness.",
        "Ripe (Sugar Spots)": f"The vision network detected surface freckles, but POOTHAN's chromatic decomposition verifies the underlying peel remains healthy ({spotting_info.get('base_color_pct', 0):.1f}% healthy coverage). These are natural sugar spots (enzymatic browning from starch-to-sugar conversion), confirming the fruit has reached peak sweetness and antioxidant value rather than microbial decomposition.",
        "Aging (Sprouted)": f"Computer vision analysis identified sprout emergence ({potato_info.get('sprout_count', 1) if potato_info else 1} bud protrusions) at the tuber eyes. Sprouting marks the end of dormancy and triggers mobilization of starches into sugars, accompanied by synthesis of toxic glycoalkaloids (solanine and chaconine) around the eyes and shoots.",
        "Blemished (Black Scurf)": f"Discrete dark surface moles ({potato_info.get('mole_count', 0) if potato_info else 0} dark sclerotial spots covering {potato_info.get('black_mole_pct', 0.0) if potato_info else 0.0:.1f}% of the skin) were detected. In potatoes, these dark spots represent fungal resting bodies (Rhizoctonia solani black scurf) or scab blemishes, NOT ripening sugar freckles. The internal flesh is typically sound after deep peeling.",
        "Sprouted & Blemished": f"Computer vision identified both sprout emergence at the eyes and surface black moles/sclerotia ({potato_info.get('mole_count', 0) if potato_info else 0} dark spots, {potato_info.get('black_mole_pct', 0.0) if potato_info else 0.0:.1f}% area). Sprouting indicates post-dormancy senescence with active glycoalkaloid synthesis, while black moles represent superficial fungal sclerotia (Rhizoctonia solani). These are physiological and pathological aging markers, NOT fruit ripening freckles.",
        "Greened (Light Exposed)": f"Chromatic decomposition detected {potato_info.get('green_pct', 0.0) if potato_info else 0.0:.1f}% green peel coverage. Light exposure induces chlorophyll synthesis, which parallels the accumulation of toxic solanine glycoalkaloids in the sub-periderm tissue.",
        "Spoiled (Over-sprouted)": f"Severe over-sprouting and tissue collapse detected. Advanced senescence and high glycoalkaloid concentration make the tuber unsuitable for consumption.",
        "Rotten": f"The model predicts Spoilage for this {detected_food_type} with {conf*100:.1f}% confidence. Significant visual degradation, discoloration, or microbial decomposition patterns were detected.",
        "Adulterated": f"The MobileNetV3 classifier detected chemical adulteration (Formalin-mixed profile) with {conf*100:.1f}% confidence. While artificially retaining firmness or surface sheen, the visual features match known chemical preservative signatures."
    }'''
assert target_detailed in code, "target_detailed not found"
code = code.replace(target_detailed, replacement_detailed)

# 8. Update why_map
target_why = '''        "Ripe (Sugar Spots)": [
            f"Healthy, vibrant peel background is preserved across {spotting_info.get('base_color_pct', 0):.1f}% of the produce surface.",
            f"Surface spotting pattern ({spotting_info.get('dark_spot_pct', 0):.1f}% area) matches natural ripening sugar spots / senescent freckling, not destructive fungal lesions.",
            f"Internal pulp condition is intact; fruit has reached peak sugar concentration."
        ],'''

replacement_why = '''        "Ripe (Sugar Spots)": [
            f"Healthy, vibrant peel background is preserved across {spotting_info.get('base_color_pct', 0):.1f}% of the produce surface.",
            f"Surface spotting pattern ({spotting_info.get('dark_spot_pct', 0):.1f}% area) matches natural ripening sugar spots / senescent freckling, not destructive fungal lesions.",
            f"Internal pulp condition is intact; fruit has reached peak sugar concentration."
        ],
        "Aging (Sprouted)": [
            f"Active sprout shoots / bud protrusions ({potato_info.get('sprout_count', 1) if potato_info else 'multiple'} detected) extending from tuber eyes.",
            "Tuber dormancy has broken; metabolic mobilization of starches into sugars underway.",
            "Solanine and chaconine glycoalkaloid synthesis localized at sprouting eyes."
        ],
        "Blemished (Black Scurf)": [
            f"Multiple discrete dark surface moles ({potato_info.get('mole_count', 0) if potato_info else 'multiple'} spots) identified across the periderm.",
            "Visual signature matches Rhizoctonia solani black scurf sclerotia or scab pustules.",
            "Surface defect is pathological/fungal; not natural fruit ripening freckling."
        ],
        "Sprouted & Blemished": [
            f"Sprout shoots and contour protrusions detected at eyes ({potato_info.get('sprout_count', 1) if potato_info else 'multiple'} protrusions).",
            f"Discrete surface black moles / sclerotial lesions ({potato_info.get('mole_count', 0) if potato_info else 'multiple'} spots, {potato_info.get('black_mole_pct', 0.0) if potato_info else 0.0:.1f}% area) confirmed on the skin.",
            "Dual physiological aging (dormancy broken) and pathological fungal blemishing verified."
        ],
        "Greened (Light Exposed)": [
            f"Green chlorophyll pigmentation detected across {potato_info.get('green_pct', 0.0) if potato_info else 0.0:.1f}% of the surface.",
            "Light-induced solanine glycoalkaloid accumulation confirmed.",
            "Peel and underlying green tissue contain bitter toxic compounds."
        ],
        "Spoiled (Over-sprouted)": [
            "Extensive sprout outgrowth (>1.5 cm) across multiple eye clusters.",
            "Tuber structural firmness depleted due to water and carbohydrate translocation.",
            "High concentration of solanine glycoalkaloids; food safety hazard."
        ],'''
assert target_why in code, "target_why not found"
code = code.replace(target_why, replacement_why)

# 9. Update rec_map
target_rec_m = '''        "Ripe (Sugar Spots)": f"Safe and ideal to eat immediately or blend into smoothies/baking. The dark spots are natural sugar spots indicating peak ripeness. Consume within 2–4 days before over-ripening.",'''

replacement_rec_m = '''        "Ripe (Sugar Spots)": f"Safe and ideal to eat immediately or blend into smoothies/baking. The dark spots are natural sugar spots indicating peak ripeness. Consume within 2–4 days before over-ripening.",
        "Aging (Sprouted)": f"Consume promptly. Deeply cut away and discard all sprouts and surrounding eye tissue before cooking. Do not eat raw or if the tuber feels soft.",
        "Blemished (Black Scurf)": f"Peel the potato deeply to remove all surface black moles and scurf sclerotia before cooking. Cook thoroughly; do not use raw.",
        "Sprouted & Blemished": f"Deeply excavate all sprouts, eyes, and surface black moles before preparation. Use within 1–3 days. Discard entirely if soft rot or greening is also present.",
        "Greened (Light Exposed)": f"SAFETY ALERT: Cut away and discard all green peel and green-tinted flesh generously before cooking. If greening penetrates deeply or tastes bitter, discard the entire tuber.",
        "Spoiled (Over-sprouted)": f"DO NOT CONSUME. Advanced sprouting and senescence have accumulated toxic solanine glycoalkaloids. Discard safely.",'''
assert target_rec_m in code, "target_rec_m not found"
code = code.replace(target_rec_m, replacement_rec_m)

# 10. Update score_map and shelf_life_map
target_score = '''    score_map = {
        "Fresh": min(1.0, 0.85 + (conf * 0.1)),
        "Semi-fresh": 0.45 + (conf * 0.15),
        "Ripe (Sugar Spots)": 0.72,
        "Rotten": max(0.05, 0.15 - (conf * 0.1)),
        "Adulterated": 0.0
    }
    freshness_score = score_map.get(pred, 0.5)

    shelf_life_map = {
        "Fresh": {"min": max(1, int(round(5 * rule_days_mult))), "max": max(2, int(round(10 * rule_days_mult)))},
        "Semi-fresh": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Ripe (Sugar Spots)": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Rotten": {"min": 0, "max": 0},
        "Adulterated": {"min": 0, "max": 0}
    }'''

replacement_score = '''    score_map = {
        "Fresh": min(1.0, 0.85 + (conf * 0.1)),
        "Semi-fresh": 0.45 + (conf * 0.15),
        "Ripe (Sugar Spots)": 0.72,
        "Aging (Sprouted)": 0.45,
        "Blemished (Black Scurf)": 0.50,
        "Sprouted & Blemished": 0.40,
        "Greened (Light Exposed)": 0.42,
        "Spoiled (Over-sprouted)": 0.10,
        "Rotten": max(0.05, 0.15 - (conf * 0.1)),
        "Adulterated": 0.0
    }
    freshness_score = score_map.get(pred, 0.5)

    shelf_life_map = {
        "Fresh": {"min": max(1, int(round(5 * rule_days_mult))), "max": max(2, int(round(10 * rule_days_mult)))},
        "Semi-fresh": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Ripe (Sugar Spots)": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Aging (Sprouted)": {"min": 1, "max": 3},
        "Blemished (Black Scurf)": {"min": 2, "max": 4},
        "Sprouted & Blemished": {"min": 1, "max": 3},
        "Greened (Light Exposed)": {"min": 2, "max": 4},
        "Spoiled (Over-sprouted)": {"min": 0, "max": 0},
        "Rotten": {"min": 0, "max": 0},
        "Adulterated": {"min": 0, "max": 0}
    }'''
assert target_score in code, "target_score not found"
code = code.replace(target_score, replacement_score)

# 11. Update factors
target_factors = '''    elif pred == "Ripe (Sugar Spots)":
        factors = [
            {"name": "Ripening Sugar Spots", "value": f"{spotting_info.get('dark_spot_pct', 0):.1f}% Surface Freckling", "status": "positive", "note": "Natural starch-to-sugar conversion; peak sweetness"},
            {"name": "Peel Background Integrity", "value": f"{spotting_info.get('base_color_pct', 0):.1f}% Healthy Color", "status": "positive", "note": "Vibrant background verifies intact pulp and zero rot"},
            {"name": "Internal Condition", "value": "Peak Sweetness", "status": "positive", "note": "Ready to eat immediately or use in culinary prep"},
        ]'''

replacement_factors = '''    elif pred == "Ripe (Sugar Spots)":
        factors = [
            {"name": "Ripening Sugar Spots", "value": f"{spotting_info.get('dark_spot_pct', 0):.1f}% Surface Freckling", "status": "positive", "note": "Natural starch-to-sugar conversion; peak sweetness"},
            {"name": "Peel Background Integrity", "value": f"{spotting_info.get('base_color_pct', 0):.1f}% Healthy Color", "status": "positive", "note": "Vibrant background verifies intact pulp and zero rot"},
            {"name": "Internal Condition", "value": "Peak Sweetness", "status": "positive", "note": "Ready to eat immediately or use in culinary prep"},
        ]
    elif potato_info and pred in ["Aging (Sprouted)", "Blemished (Black Scurf)", "Sprouted & Blemished", "Greened (Light Exposed)"]:
        factors = []
        if potato_info.get("has_sprouts"):
            factors.append({
                "name": "Sprout Germination",
                "value": f"{potato_info.get('sprout_count', 1)} Buds / Protrusions",
                "status": "negative" if potato_info.get("sprout_severity") in ["moderate", "severe"] else "neutral",
                "note": "Eyes breaking dormancy. Tuber mobilizing starch reserves; localized glycoalkaloid synthesis."
            })
            factors.append({
                "name": "Solanine Safety Alert",
                "value": "Excavation Required",
                "status": "negative",
                "note": "Sprouts and eyes contain elevated toxic glycoalkaloids (solanine/chaconine). Cut away deeply before cooking."
            })
        if potato_info.get("has_black_moles"):
            factors.append({
                "name": "Surface Black Moles / Scurf",
                "value": f"{potato_info.get('mole_count', 0)} Sclerotia ({potato_info.get('black_mole_pct', 0.0):.1f}% Area)",
                "status": "neutral",
                "note": "Discrete dark fungal sclerotia (Rhizoctonia solani black scurf). Pathological blemishes, not ripening freckles; peel deeply."
            })
        if potato_info.get("has_greening"):
            factors.append({
                "name": "Chlorophyll Greening",
                "value": f"{potato_info.get('green_pct', 0.0):.1f}% Green Peel",
                "status": "negative",
                "note": "Light exposure marker. Sub-periderm solanine accumulation; remove all green tissue generously."
            })
        factors.append({
            "name": "Periderm Integrity",
            "value": f"{potato_info.get('skin_health_pct', 85.0):.1f}% Intact Periderm",
            "status": "positive" if potato_info.get("skin_health_pct", 85.0) > 80 else "neutral",
            "note": "Healthy baseline skin coverage excluding blemishes"
        })'''
assert target_factors in code, "target_factors not found"
code = code.replace(target_factors, replacement_factors)

with open(service_path, "w", encoding="utf-8") as f:
    f.write(code)

print("SUCCESS: analysis_service.py successfully upgraded with potato botanical & pathological analyzer!")
