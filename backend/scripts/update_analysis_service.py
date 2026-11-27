import os

path = r"D:\Joseph s Files\Research\POOTHAN — See Freshness. Predict Shelf Life\backend\app\services\analysis_service.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

target1 = """    if pred in ["Rotten", "Semi-fresh"] and is_sugar_spotted:
        pred = "Ripe (Sugar Spots)"
        conf = max(conf, 0.92)"""

replacement1 = """    if pred in ["Rotten", "Semi-fresh"] and is_sugar_spotted:
        pred = "Ripe (Sugar Spots)"
        conf = max(conf, 0.92)

    # 4b. Multi-Produce Neuro-Symbolic Rule Engine (20-Food Guardrail)
    rule_reasons = []
    rule_flags = []
    rule_fired = []
    rule_days_mult = 1.0

    try:
        from app.services.rule_engine import extract_features, apply_rules, load_rules
        import os, json

        if not hasattr(perform_real_image_analysis, "_cached_rules"):
            r_path = os.path.join(os.path.dirname(__file__), "food_rules.json")
            t_path = os.path.join(os.path.dirname(__file__), "thresholds.json")
            perform_real_image_analysis._cached_rules = load_rules(r_path)
            with open(t_path, "r", encoding="utf-8") as f_thr:
                perform_real_image_analysis._cached_thresholds = json.load(f_thr)

        r_data = perform_real_image_analysis._cached_rules
        t_data = perform_real_image_analysis._cached_thresholds

        food_norm = (detected_food_type or "").lower().replace(" ", "_")
        aliases = {
            "bellpepper": "bell_pepper",
            "bittergourd": "bitter_gourd",
            "capciscum": "capsicum",
            "chilepepper": "chile_pepper",
            "okara": "okra"
        }
        food_key = aliases.get(food_norm, food_norm)

        if food_key in r_data["foods"] and food_key in t_data:
            cv2_bgr = cv2.cvtColor(enhanced_np, cv2.COLOR_RGB2BGR)
            per_obj = r_data["foods"][food_key].get("per_object", False)
            rule_feats = extract_features(cv2_bgr, per_object=per_obj)

            if rule_feats is not None:
                base_days_ref = 7.0 if pred == "Fresh" else (3.0 if pred in ["Semi-fresh", "Ripe (Sugar Spots)"] else 0.0)
                rule_out = apply_rules(
                    food=food_key,
                    feats=rule_feats,
                    model_out={"label": "Rotten" if pred in ["Rotten", "Adulterated"] else "Fresh", "probs": probs, "days": base_days_ref},
                    data=r_data,
                    thresholds=t_data
                )
                rule_reasons = rule_out.get("reasons", [])
                rule_flags = rule_out.get("flags", [])
                rule_fired = rule_out.get("fired", [])

                if base_days_ref > 0 and rule_out.get("days") is not None:
                    rule_days_mult = max(0.2, min(1.0, rule_out["days"] / base_days_ref))

                # Hard or Soft Rotten rule fired -> Enforce Rotten
                if rule_out["label"] == "Rotten" and pred != "Adulterated":
                    pred = "Rotten"
                    conf = max(conf, 0.95)
                # Protect step triggered: Model predicted Rotten, but biological rule engine protected it
                elif rule_out["label"] != "Rotten" and pred == "Rotten":
                    pred = "Ripe (Sugar Spots)" if "banana" in food_key else "Semi-fresh"
                    conf = max(conf, 0.88)
    except Exception as e:
        logger.warning(f"Neuro-Symbolic Rule Engine bypassed: {e}")"""

target2 = """    shelf_life_map = {
        "Fresh": {"min": 5, "max": 10},
        "Semi-fresh": {"min": 2, "max": 4},
        "Ripe (Sugar Spots)": {"min": 2, "max": 4},
        "Rotten": {"min": 0, "max": 0},
        "Adulterated": {"min": 0, "max": 0}
    }"""

replacement2 = """    shelf_life_map = {
        "Fresh": {"min": max(1, int(round(5 * rule_days_mult))), "max": max(2, int(round(10 * rule_days_mult)))},
        "Semi-fresh": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Ripe (Sugar Spots)": {"min": max(1, int(round(2 * rule_days_mult))), "max": max(1, int(round(4 * rule_days_mult)))},
        "Rotten": {"min": 0, "max": 0},
        "Adulterated": {"min": 0, "max": 0}
    }"""

target3 = """    top_candidates = food_result.get('top_candidates', [])"""

replacement3 = """    if rule_reasons:
        factors.append({
            "name": "Biological Rule Engine",
            "value": f"{len(rule_fired)} Rules Active",
            "status": "positive" if pred in ["Fresh", "Ripe (Sugar Spots)"] else "negative",
            "note": "; ".join(rule_reasons[:2])
        })
    if rule_flags:
        for flag_text in rule_flags:
            factors.append({
                "name": "Produce Safety Alert",
                "value": "Caution",
                "status": "negative",
                "note": flag_text
            })

    top_candidates = food_result.get('top_candidates', [])"""

assert target1 in content, "target1 not found in analysis_service.py"
assert target2 in content, "target2 not found in analysis_service.py"
assert target3 in content, "target3 not found in analysis_service.py"

content = content.replace(target1, replacement1)
content = content.replace(target2, replacement2)
content = content.replace(target3, replacement3)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: Rule Engine successfully integrated into analysis_service.py!")
