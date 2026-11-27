import os

path = r"D:\Joseph s Files\Research\POOTHAN — See Freshness. Predict Shelf Life\backend\app\services\analysis_service.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

target = '''    top_candidates = food_result.get('top_candidates', [])
    if len(top_candidates) > 1 and top_candidates[1].get('confidence', 0) > 0.03:
        alt_str = f"Runner-up match: {top_candidates[1]['food_type']} ({top_candidates[1]['confidence']*100:.1f}%)"
        factors.append({
            "name": "Candidate Verification",
            "value": f"{detected_food_conf*100:.1f}% Top-1",
            "status": "positive" if detected_food_conf > 0.75 else "neutral",
            "note": alt_str
        })'''

replacement = '''    top_candidates = food_result.get('top_candidates', [])
    if len(top_candidates) > 1 and top_candidates[1].get('confidence', 0) > 0.03:
        alt_str = f"Runner-up match: {top_candidates[1]['food_type']} ({top_candidates[1]['confidence']*100:.1f}%)"
        factors.append({
            "name": "Candidate Verification",
            "value": f"{detected_food_conf*100:.1f}% Top-1",
            "status": "positive" if detected_food_conf > 0.75 else "neutral",
            "note": alt_str
        })

        # Botanical Confusable Pair Discrimination
        try:
            from app.services.food_knowledge_service import FoodKnowledgeService
            confusable_note = FoodKnowledgeService.get_confusable_advice(detected_food_type, top_candidates[1]['food_type'])
            if confusable_note:
                factors.append({
                    "name": "Botanical Discrimination",
                    "value": "Validated",
                    "status": "positive",
                    "note": confusable_note
                })
        except Exception as e:
            logger.warning(f"Confusable advice check bypassed: {e}")'''

target_rec = '''    rec = rec_map.get(pred, f"The image is classified as {freshness_stage}.")'''

replacement_rec = '''    rec = rec_map.get(pred, f"The image is classified as {freshness_stage}.")
    try:
        from app.services.food_knowledge_service import FoodKnowledgeService
        expert_advice = FoodKnowledgeService.get_scientific_storage_recommendation(detected_food_type, freshness_stage)
        if expert_advice:
            rec = f"{rec} {expert_advice}"
    except Exception:
        pass'''

assert target in content, "target not found in analysis_service.py"
assert target_rec in content, "target_rec not found in analysis_service.py"

content = content.replace(target, replacement)
content = content.replace(target_rec, replacement_rec)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: analysis_service.py upgraded with Food Knowledge Service!")
