import os
import torch

food_file = "backend/train_food_detector.py"
with open(food_file, "r", encoding="utf-8") as f:
    text = f.read()

text = text.replace("BATCH_SIZE  = 128", "BATCH_SIZE  = 64")
text = text.replace("NUM_WORKERS = 4", "NUM_WORKERS = 0")
text = text.replace(", pin_memory=True, prefetch_factor=2, persistent_workers=True", ", pin_memory=True")

old_code = """    # Replace classifier head for our N classes
    in_features = model.classifier[1].in_features
    model.classifier[1] = nn.Linear(in_features, len(classes))
    model = model.to(device)

    # Resume from existing v2 checkpoint if available
    best_val_acc = 0.0
    start_epoch = 1
    if OUT_MODEL.exists():
        try:
            ckpt = torch.load(OUT_MODEL, map_location=device)
            if ckpt.get("num_classes") == len(classes) and ckpt.get("classes") == classes:
                model.load_state_dict(ckpt["model_state"])
                best_val_acc = ckpt.get("val_acc", 0.0)
                start_epoch = ckpt.get("epoch", 0) + 1
                print(f"[Resume] Successfully loaded existing checkpoint! (Previous Epoch {ckpt.get('epoch', 0)}, Val Acc: {best_val_acc:.2f}%)")
        except Exception as e:
            print(f"[Warning] Could not resume from checkpoint, starting fresh: {e}")"""

new_code = """    # Replace classifier head for our N classes
    in_features = model.classifier[1].in_features
    best_val_acc = 0.0
    start_epoch = 1
    if OUT_MODEL.exists():
        try:
            ckpt = torch.load(OUT_MODEL, map_location=device)
            old_classes = ckpt.get("classes", [])
            old_state = ckpt.get("model_state", ckpt)
            model_dict = model.state_dict()
            pretrained_dict = {k: v for k, v in old_state.items() if k in model_dict and "classifier.1" not in k}
            model_dict.update(pretrained_dict)
            model.load_state_dict(model_dict)
            print(f"[Warm-Start] Loaded feature backbone from existing {OUT_MODEL.name}", flush=True)
            if old_classes == classes:
                model.classifier[1] = nn.Linear(in_features, len(classes))
                model.load_state_dict(old_state)
                best_val_acc = ckpt.get("val_acc", 0.0)
                start_epoch = ckpt.get("epoch", 0) + 1
                print(f"[Resume] Exact match on {len(classes)} classes!", flush=True)
            else:
                new_head = nn.Linear(in_features, len(classes))
                if "classifier.1.weight" in old_state and "classifier.1.bias" in old_state:
                    old_w = old_state["classifier.1.weight"]
                    old_b = old_state["classifier.1.bias"]
                    for new_idx, cls_name in enumerate(classes):
                        if cls_name in old_classes:
                            old_idx = old_classes.index(cls_name)
                            new_head.weight.data[new_idx] = old_w[old_idx]
                            new_head.bias.data[new_idx] = old_b[old_idx]
                    transferred = [c for c in classes if c in old_classes]
                    print(f"[Warm-Start] Transferred {len(transferred)} existing class weights, initialized {len(classes)-len(transferred)} new classes.", flush=True)
                model.classifier[1] = new_head
        except Exception as e:
            print(f"[Warning] Starting fresh classifier: {e}", flush=True)
            model.classifier[1] = nn.Linear(in_features, len(classes))
    else:
        model.classifier[1] = nn.Linear(in_features, len(classes))
    model = model.to(device)"""

text = text.replace(old_code, new_code)
with open(food_file, "w", encoding="utf-8") as f:
    f.write(text)

print("Updated train_food_detector.py successfully!")

# Also update train_freshness_model.py
fresh_file = "backend/train_freshness_model.py"
with open(fresh_file, "r", encoding="utf-8") as f:
    text2 = f.read()
text2 = text2.replace("BATCH_SIZE  = 128", "BATCH_SIZE  = 64")
text2 = text2.replace("NUM_WORKERS = 4", "NUM_WORKERS = 0")
text2 = text2.replace(", pin_memory=True, prefetch_factor=2, persistent_workers=True", ", pin_memory=True")
with open(fresh_file, "w", encoding="utf-8") as f:
    f.write(text2)

print("Updated train_freshness_model.py successfully!")
