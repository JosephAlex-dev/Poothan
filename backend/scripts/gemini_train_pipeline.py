"""
POOTHAN Gemini AI Training, Teacher Curation & Knowledge Distillation Pipeline
==============================================================================
Integrates Gemini Vision (authenticated securely via Gemi_.txt) with POOTHAN's
training datasets and PyTorch models:
  1. curate     -- Uses Gemini Vision as a Teacher to audit images in dataset/train
                   (or a confined dataset dir), flagging mislabels, blur, or OOD
                   samples and writing a verified manifest.
  2. export-sft -- Exports a Gemini Supervised Fine-Tuning (SFT) JSONL dataset
                   from curated samples + POOTHAN botanical food knowledge.
  3. finetune   -- Incrementally distills Gemini-verified corrections into POOTHAN's
                   PyTorch classifiers (with automatic backup of existing weights).

Usage (from backend/):
  .\\venv\\Scripts\\python.exe scripts\\gemini_train_pipeline.py --mode curate --limit 20
  .\\venv\\Scripts\\python.exe scripts\\gemini_train_pipeline.py --mode export-sft --limit 50
  .\\venv\\Scripts\\python.exe scripts\\gemini_train_pipeline.py --mode all --limit 20
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure backend/ is importable when run as a script
BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent.resolve()
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from PIL import Image

from app.services.gemini_credentials import load_gemini_credentials
from app.services.gemini_service import gemini_service
from app.utils.logging import redact_secrets
from app.utils.path_security import resolve_confined_path, sanitize_category_name

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
REPORTS_DIR = (BACKEND_DIR / "ml_reports").resolve()
DEFAULT_CURATION_REPORT = REPORTS_DIR / "gemini_curation_report.json"
DEFAULT_SFT_JSONL = REPORTS_DIR / "gemini_sft_dataset.jsonl"


def _resolve_dataset_dir(dataset_arg: Optional[str]) -> Path:
    if not dataset_arg:
        default_dir = (PROJECT_ROOT / "dataset" / "train").resolve()
        default_dir.mkdir(parents=True, exist_ok=True)
        return default_dir
    return resolve_confined_path(PROJECT_ROOT, dataset_arg)


def collect_labeled_images(dataset_dir: Path, limit: int = 50) -> List[Dict[str, Any]]:
    """Collect (image_path, class_label) pairs strictly confined inside dataset_dir."""
    samples: List[Dict[str, Any]] = []
    if not dataset_dir.is_dir():
        return samples

    for class_dir in sorted(dataset_dir.iterdir()):
        if not class_dir.is_dir():
            continue
        try:
            label = sanitize_category_name(class_dir.name)
        except ValueError:
            continue
        for img_path in sorted(class_dir.iterdir()):
            if not img_path.is_file() or img_path.suffix.lower() not in IMAGE_EXTS:
                continue
            resolved_img = img_path.resolve()
            if not resolved_img.is_relative_to(dataset_dir.resolve()):
                continue
            samples.append({"path": resolved_img, "label": label})
            if len(samples) >= limit:
                return samples
    return samples


def curate_with_gemini(dataset_dir: Path, limit: int = 25) -> Dict[str, Any]:
    """
    Use Gemini Vision as a Teacher model to verify labels and filter OOD/corrupt images.
    """
    creds = load_gemini_credentials()
    if not creds.is_configured:
        raise RuntimeError("Gemini credentials are not configured. Check Gemi_.txt or environment variables.")

    samples = collect_labeled_images(dataset_dir, limit=limit)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    verified: List[Dict[str, Any]] = []
    flagged: List[Dict[str, Any]] = []

    for item in samples:
        img_path: Path = item["path"]
        expected_label: str = item["label"]
        rel_path = str(img_path.relative_to(PROJECT_ROOT))
        try:
            img_bytes = img_path.read_bytes()
            gemini_res = gemini_service.analyze_produce_image(
                image_bytes=img_bytes,
                local_food_type=expected_label,
                local_food_confidence=1.0,
                local_freshness_label="Unknown",
                local_freshness_confidence=0.0,
            )
            if not gemini_res:
                flagged.append({
                    "relative_path": rel_path,
                    "expected_label": expected_label,
                    "reason": "Gemini API returned no response",
                })
                continue

            is_food = bool(gemini_res.get("is_food", True))
            g_food = str(gemini_res.get("food_type", "")).strip()
            agree = is_food and (expected_label.lower() in g_food.lower() or g_food.lower() in expected_label.lower())

            entry = {
                "relative_path": rel_path,
                "expected_label": expected_label,
                "gemini_food_type": g_food,
                "gemini_freshness_stage": gemini_res.get("freshness_stage", "unknown"),
                "gemini_freshness_score": gemini_res.get("freshness_score"),
                "gemini_confidence": gemini_res.get("confidence"),
                "visual_notes": gemini_res.get("overall_visual_note"),
                "summary": gemini_res.get("summary_explanation"),
                "recommendation": gemini_res.get("recommendation"),
                "is_food": is_food,
                "label_agreement": agree,
                "model": gemini_res.get("_gemini_model"),
            }
            if is_food and agree:
                verified.append(entry)
            else:
                entry["reason"] = "Non-food detected" if not is_food else f"Label mismatch (expected {expected_label}, got {g_food})"
                flagged.append(entry)

            time.sleep(0.25)
        except Exception as exc:
            flagged.append({
                "relative_path": rel_path,
                "expected_label": expected_label,
                "reason": redact_secrets(str(exc)),
            })

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_name": creds.project_name,
        "project_number": creds.project_number,
        "dataset_relative_dir": str(dataset_dir.relative_to(PROJECT_ROOT)),
        "total_inspected": len(samples),
        "verified_count": len(verified),
        "flagged_count": len(flagged),
        "verified": verified,
        "flagged": flagged,
    }
    DEFAULT_CURATION_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def export_gemini_sft_jsonl(dataset_dir: Path, limit: int = 50) -> Dict[str, Any]:
    """
    Export Gemini Supervised Fine-Tuning (SFT) JSONL records combining image inputs
    with verified/curated labels and POOTHAN botanical guidance.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    curated_map: Dict[str, Dict[str, Any]] = {}
    if DEFAULT_CURATION_REPORT.is_file():
        try:
            rep = json.loads(DEFAULT_CURATION_REPORT.read_text(encoding="utf-8"))
            for item in rep.get("verified", []):
                curated_map[item["relative_path"]] = item
        except Exception:
            pass

    samples = collect_labeled_images(dataset_dir, limit=limit)
    written = 0
    with DEFAULT_SFT_JSONL.open("w", encoding="utf-8") as fout:
        for item in samples:
            img_path: Path = item["path"]
            rel_path = str(img_path.relative_to(PROJECT_ROOT))
            curated = curated_map.get(rel_path, {})

            with Image.open(img_path) as img:
                rgb = img.convert("RGB")
                rgb.thumbnail((512, 512))
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=82)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")

            target_payload = {
                "is_food": True,
                "food_type": curated.get("gemini_food_type") or item["label"],
                "freshness_stage": curated.get("gemini_freshness_stage") or "unknown",
                "summary_explanation": curated.get("summary") or f"Identified as {item['label']}.",
                "recommendation": curated.get("recommendation") or "Store appropriately for this produce type.",
            }

            sft_record = {
                "systemInstruction": {
                    "parts": [{
                        "text": "You are POOTHAN, a post-harvest agricultural food identification and freshness classifier."
                    }]
                },
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": "Identify the produce item, assess freshness stage, and provide safe storage advice as JSON."},
                            {"inlineData": {"mimeType": "image/jpeg", "data": b64}},
                        ],
                    },
                    {
                        "role": "model",
                        "parts": [{"text": json.dumps(target_payload, ensure_ascii=False)}],
                    },
                ],
            }
            fout.write(json.dumps(sft_record, ensure_ascii=False) + "\n")
            written += 1

    return {
        "sft_jsonl_relative_path": str(DEFAULT_SFT_JSONL.relative_to(PROJECT_ROOT)),
        "records_written": written,
    }


def finetune_local_detector_from_curated(
    dataset_dir: Path,
    epochs: int = 2,
    lr: float = 5e-5,
    apply_checkpoint: bool = False,
) -> Dict[str, Any]:
    """
    Incremental PyTorch distillation/fine-tuning on Gemini-verified & user-corrected samples.
    Writes a candidate checkpoint to backend/models/food_detector_gemini_tuned.pth
    (and only updates food_detector_v4.pth when apply_checkpoint=True after backup).
    """
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader, Dataset
    from torchvision import transforms
    from torchvision.models import efficientnet_b0

    base_ckpt_path = (BACKEND_DIR / "models" / "food_detector_v4.pth").resolve()
    if not base_ckpt_path.is_file():
        raise FileNotFoundError("Base food_detector_v4.pth checkpoint not found.")

    ckpt = torch.load(base_ckpt_path, map_location="cpu", weights_only=False)
    classes: List[str] = ckpt.get("classes", [])
    class_to_idx = {c.lower(): i for i, c in enumerate(classes)}

    # Prefer Gemini-verified records if available; fall back to dataset_dir
    train_pairs: List[tuple[Path, int]] = []
    if DEFAULT_CURATION_REPORT.is_file():
        rep = json.loads(DEFAULT_CURATION_REPORT.read_text(encoding="utf-8"))
        for item in rep.get("verified", []):
            lbl = str(item.get("expected_label", "")).replace(" ", "").lower()
            if lbl in class_to_idx:
                p = resolve_confined_path(PROJECT_ROOT, item["relative_path"])
                if p.is_file():
                    train_pairs.append((p, class_to_idx[lbl]))

    if not train_pairs:
        for item in collect_labeled_images(dataset_dir, limit=200):
            lbl = item["label"].replace(" ", "").lower()
            if lbl in class_to_idx:
                train_pairs.append((item["path"], class_to_idx[lbl]))

    if not train_pairs:
        return {
            "status": "skipped",
            "reason": "No matching samples aligned with the 20 base V4 classes.",
            "samples_used": 0,
        }

    tf = transforms.Compose([
        transforms.Resize(256),
        transforms.RandomResizedCrop(224, scale=(0.8, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ])

    class _PairDataset(Dataset):
        def __len__(self):
            return len(train_pairs)

        def __getitem__(self, idx):
            p, y = train_pairs[idx]
            with Image.open(p) as im:
                return tf(im.convert("RGB")), y

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = efficientnet_b0(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(classes))
    model.load_state_dict(ckpt.get("model_state", ckpt))
    model.to(device)
    model.train()

    loader = DataLoader(_PairDataset(), batch_size=min(16, len(train_pairs)), shuffle=True)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    criterion = nn.CrossEntropyLoss()

    final_loss = 0.0
    for _ in range(max(1, epochs)):
        running_loss = 0.0
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            optimizer.zero_grad()
            logits = model(xb)
            loss = criterion(logits, yb)
            loss.backward()
            optimizer.step()
            running_loss += float(loss.item()) * xb.size(0)
        final_loss = running_loss / len(train_pairs)

    out_candidate = (BACKEND_DIR / "models" / "food_detector_gemini_tuned.pth").resolve()
    torch.save({
        "classes": classes,
        "model_state": model.state_dict(),
        "source": "gemini-curated-finetune",
        "samples_used": len(train_pairs),
        "final_loss": round(final_loss, 5),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }, out_candidate)

    if apply_checkpoint:
        backup_path = (BACKEND_DIR / "models" / "food_detector_v4.pre_gemini.bak.pth").resolve()
        if not backup_path.exists():
            shutil.copy2(str(base_ckpt_path), str(backup_path))
        shutil.copy2(str(out_candidate), str(base_ckpt_path))

    return {
        "status": "completed",
        "samples_used": len(train_pairs),
        "epochs": epochs,
        "final_loss": round(final_loss, 5),
        "candidate_checkpoint": str(out_candidate.relative_to(PROJECT_ROOT)),
        "applied_to_v4": apply_checkpoint,
    }


def main():
    parser = argparse.ArgumentParser(description="POOTHAN Gemini AI Curation & Training Pipeline")
    parser.add_argument("--mode", choices=["curate", "export-sft", "finetune", "all"], default="all")
    parser.add_argument("--dataset", default="dataset/train", help="Relative dataset path inside project root")
    parser.add_argument("--limit", type=int, default=25, help="Max images to inspect")
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--apply", action="store_true", help="Promote fine-tuned weights to food_detector_v4.pth after backup")
    args = parser.parse_args()

    dataset_dir = _resolve_dataset_dir(args.dataset)
    summary: Dict[str, Any] = {}

    if args.mode in ("curate", "all"):
        summary["curation"] = curate_with_gemini(dataset_dir, limit=max(1, args.limit))
    if args.mode in ("export-sft", "all"):
        summary["sft_export"] = export_gemini_sft_jsonl(dataset_dir, limit=max(1, args.limit))
    if args.mode in ("finetune", "all"):
        summary["finetune"] = finetune_local_detector_from_curated(
            dataset_dir,
            epochs=max(1, args.epochs),
            apply_checkpoint=args.apply,
        )

    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
