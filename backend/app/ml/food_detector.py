import torch
import torchvision.transforms as transforms
from torchvision.models import efficientnet_b0, EfficientNet_B0_Weights
from PIL import Image
import os
import json

# ---------------------------------------------------------------------------
# POOTHAN Food Detector — V4 Integration
# Model selection is controlled by the FOOD_DETECTOR_VERSION environment
# variable (set in backend/.env).  Set it to "v2" to roll back without any
# source-code change.
# ---------------------------------------------------------------------------

class FoodTypePredictor:
    def __init__(self, device=None):
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        from app.config import settings
        from app.utils.path_security import resolve_project_override_path
        from pathlib import Path
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        project_root = Path(base_dir).parent.resolve()

        # Resolve which checkpoint to load based on config ----------------
        version = settings.food_detector_version.strip().lower()

        v4_path = (
            str(resolve_project_override_path(settings.food_detector_v4_path, project_root))
            if settings.food_detector_v4_path.strip()
            else os.path.join(base_dir, "models", "food_detector_v4.pth")
        )
        v2_path = (
            str(resolve_project_override_path(settings.food_detector_v2_path, project_root))
            if settings.food_detector_v2_path.strip()
            else os.path.join(base_dir, "models", "food_detector_v2.pth")
        )
        custom_weights_path = os.path.join(base_dir, "custom_food_detector.pth")
        custom_classes_path = os.path.join(base_dir, "custom_food_classes.txt")

        # -- V4 path (preferred when configured) --------------------------
        if version == "v4" and os.path.exists(v4_path):
            print(f"Loading Food Detector V4 weights from: {v4_path}")
            checkpoint = torch.load(v4_path, map_location=self.device, weights_only=False)
            self.categories = checkpoint.get("classes", [])

            self.model = efficientnet_b0(weights=None)
            num_ftrs = self.model.classifier[1].in_features
            self.model.classifier[1] = torch.nn.Linear(num_ftrs, len(self.categories))

            state_dict = checkpoint.get("model_state", checkpoint)
            self.model.load_state_dict(state_dict)
            self._active_version = "v4"
            print(
                f"Food Detector V4 Active ({len(self.categories)} classes): "
                f"{self.categories}"
            )

        elif version == "v4" and not os.path.exists(v4_path):
            # V4 was explicitly requested but the file is missing — fail hard.
            raise FileNotFoundError(
                f"Food Detector V4 checkpoint not found at: {v4_path}. "
                "Do not silently fall back to V2. "
                "Restore the checkpoint or set FOOD_DETECTOR_VERSION=v2 for rollback."
            )

        # -- V2 / rollback path -------------------------------------------
        elif os.path.exists(v2_path):
            print(f"Loading Food Detector V2 weights from: {v2_path}")
            checkpoint = torch.load(v2_path, map_location=self.device, weights_only=False)
            self.categories = checkpoint.get("classes", [])

            self.model = efficientnet_b0(weights=None)
            num_ftrs = self.model.classifier[1].in_features
            self.model.classifier[1] = torch.nn.Linear(num_ftrs, len(self.categories))

            state_dict = checkpoint.get("model_state", checkpoint)
            self.model.load_state_dict(state_dict)
            self._active_version = "v2"
            print(f"Food Detector V2 Active (rollback, {len(self.categories)} classes): {self.categories}")

        # 2. Fallback to older custom weights
        elif os.path.exists(custom_weights_path) and os.path.exists(custom_classes_path):
            print("Loading custom fine-tuned EfficientNet food detector weights...")
            with open(custom_classes_path, 'r') as f:
                self.categories = [line.strip() for line in f.readlines()]

            self.model = efficientnet_b0(weights=None)
            num_ftrs = self.model.classifier[1].in_features
            self.model.classifier[1] = torch.nn.Linear(num_ftrs, len(self.categories))
            self.model.load_state_dict(torch.load(custom_weights_path, map_location=self.device, weights_only=True))
            self._active_version = "custom"

        # 3. Fallback to default ImageNet
        else:
            print("Loading default ImageNet EfficientNet food detector weights...")
            self.model = efficientnet_b0(weights=EfficientNet_B0_Weights.DEFAULT)
            self.categories = EfficientNet_B0_Weights.DEFAULT.meta["categories"]
            self._active_version = "imagenet"

        self.model.to(self.device)
        self.model.eval()

        self.norm = transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])

        self.tf_std = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

        self.tf_macro = transforms.Compose([
            transforms.Resize(288),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

        self.tf_wide = transforms.Compose([
            transforms.Resize(224),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            self.norm
        ])

    @property
    def active_model_version(self) -> str:
        """Return the active model version string ('v4', 'v2', 'custom', or 'imagenet')."""
        return self._active_version

    def detect_salient_roi(self, pil_img):
        """
        Uses OpenCV contour saliency and adaptive thresholding to detect and isolate
        the main food produce region from cluttered backgrounds or off-center phone photos.
        """
        try:
            import cv2
            import numpy as np

            img = np.array(pil_img)
            if len(img.shape) == 2:
                gray = img
            else:
                gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

            img_h, img_w = gray.shape
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)

            # Check both normal and inverted thresholding
            _, thresh1 = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            _, thresh2 = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            best_crop = pil_img
            best_bbox = [0.0, 0.0, 1.0, 1.0]
            best_score = -1.0

            for thresh in [thresh1, thresh2]:
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
                cleaned = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
                contours, _ = cv2.findContours(cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if not contours:
                    continue

                c = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(c)
                area_ratio = area / (img_w * img_h)

                # Subject must occupy between 7% and 92% of the frame
                if 0.07 <= area_ratio <= 0.92:
                    x, y, w, h = cv2.boundingRect(c)
                    cx, cy = x + w / 2, y + h / 2
                    dist_center = np.hypot(cx - img_w / 2, cy - img_h / 2) / np.hypot(img_w / 2, img_h / 2)
                    score = area_ratio * (1.0 - 0.4 * dist_center)

                    if score > best_score:
                        best_score = score
                        # Add a 15% safety padding around the detected produce
                        pad_x = int(w * 0.15)
                        pad_y = int(h * 0.15)
                        x1 = max(0, x - pad_x)
                        y1 = max(0, y - pad_y)
                        x2 = min(img_w, x + w + pad_x)
                        y2 = min(img_h, y + h + pad_y)
                        best_crop = pil_img.crop((x1, y1, x2, y2))
                        best_bbox = [round(x1 / img_w, 3), round(y1 / img_h, 3), round(x2 / img_w, 3), round(y2 / img_h, 3)]

            return best_crop, best_bbox, best_score
        except Exception:
            return pil_img, [0.0, 0.0, 1.0, 1.0], 0.5

    def predict(self, image_input, quality_meta=None):
        """
        Executes fast adaptive inference with Out-of-Distribution (OOD) validation,
        distance gating, and non-food safeguards.
        """
        try:
            if hasattr(image_input, 'seek'):
                image_input.seek(0)
            with Image.open(image_input) as img:
                image = img.convert("RGB")
        except Exception as e:
            raise ValueError(f"Invalid image format: {e}")

        # 1. Detect salient produce region & evaluate proximity/framing
        salient_crop, bbox, prominence_score = self.detect_salient_roi(image)

        # 2. Fast-Path Adaptive Inference:
        # First evaluate the focused salient region in a single fast forward pass (< 30ms)
        fast_tensor = self.tf_std(salient_crop).unsqueeze(0).to(self.device)
        with torch.no_grad():
            fast_out = self.model(fast_tensor)
            fast_probs = torch.nn.functional.softmax(fast_out, dim=1)[0]
            top_prob, top_idx = torch.topk(fast_probs, 1)
            fast_conf = float(top_prob.item())

        # If confidence is exceptionally high (> 88%), use fast-path result directly!
        # If uncertain/ambiguous, execute full multi-view ensemble for maximum research rigor.
        if fast_conf >= 0.88:
            ensemble_probs = fast_probs
            max_logit = float(fast_out.max().item())
            entropy = float(-torch.sum(ensemble_probs * torch.log(ensemble_probs + 1e-9)).item())
        else:
            views = [
                self.tf_std(image),
                self.tf_std(image.transpose(Image.FLIP_LEFT_RIGHT)),
                self.tf_macro(image),
                self.tf_wide(image),
                self.tf_std(salient_crop),
                self.tf_macro(salient_crop)
            ]
            batch = torch.stack(views).to(self.device)
            with torch.no_grad():
                outputs = self.model(batch)
                probs = torch.nn.functional.softmax(outputs, dim=1)
                weights = torch.tensor([1.0, 0.8, 1.0, 0.8, 1.5, 1.2], device=self.device).unsqueeze(1)
                ensemble_probs = (probs * weights).sum(dim=0) / weights.sum()
                ensemble_logits = (outputs * weights).sum(dim=0) / weights.sum()
                max_logit = float(ensemble_logits.max().item())
                entropy = float(-torch.sum(ensemble_probs * torch.log(ensemble_probs + 1e-9)).item())

        top_probs, top_ids = torch.topk(ensemble_probs, min(3, len(self.categories)))
        predicted_class = self.categories[top_ids[0].item()]
        confidence = top_probs[0].item()

        # Build clean candidate list
        import re
        clean_name = re.sub(r'(?<!^)(?=[A-Z])', ' ', predicted_class).replace("_", " ").title()

        top_candidates = []
        for i in range(len(top_ids)):
            raw_c = self.categories[top_ids[i].item()]
            c_name = re.sub(r'(?<!^)(?=[A-Z])', ' ', raw_c).replace("_", " ").title()
            top_candidates.append({
                "food_type": c_name,
                "confidence": round(top_probs[i].item(), 4)
            })

        # Check Open-Set Metric Learning for custom enrolled produce (e.g. Avocado, Kiwi)
        try:
            from app.ml.metric_learning import metric_learner
            metric_match = metric_learner.match(image)
            if metric_match.get("is_custom") and metric_match.get("similarity", 0) > 0.68:
                if metric_match["similarity"] > confidence:
                    clean_name = metric_match["matched_food"]
                    confidence = metric_match["similarity"]
                    predicted_class = clean_name
                    top_candidates.insert(0, {
                        "food_type": clean_name,
                        "confidence": round(confidence, 4)
                    })
        except Exception:
            pass

        # 3. Scientific Out-of-Distribution (OOD) & Non-Food Safeguard Checks:
        is_valid_food = True
        rejection_reason = None

        # Check A: Camera Distance / Small Object in Wide Frame Check
        if prominence_score > 0 and prominence_score < 0.05 and confidence < 0.90:
            is_valid_food = False
            rejection_reason = "Produce is too far from camera. Please move closer so the item fills at least 30-40% of the frame for accurate texture analysis."

        # Check B: Non-Food Human Portrait / Face / Selfie heuristic
        # Note: Red/orange/tan produce (Apple, Tomato, Mango, Potato) naturally fall inside YCrCb warm ranges,
        # and V4 label smoothing caps logits around ~4-5, so only reject when produce confidence is also weak.
        elif (skin_ratio := quality_meta.get("skin_ratio", 0.0) if quality_meta else 0.0) > 0.50 and (confidence < 0.72 or max_logit < 3.8):
            is_valid_food = False
            rejection_reason = "Non-food subject detected (human portrait, face, or background). POOTHAN analyzes agricultural produce."

        # Check C: Out-of-Distribution / Unsupported Food / Hard Ambiguous Image
        # If confidence is below 60% OR logit energy is weak OR entropy indicates high dispersion
        elif confidence < 0.60 or max_logit < 3.8 or entropy > 1.30:
            is_valid_food = False
            rejection_reason = (
                f"Item not recognized in database (Confidence: {confidence*100:.1f}%, Uncertainty Entropy: {entropy:.2f}). "
                "The image does not match any of the 20 verified produce types in our research archive with high confidence. "
                "Guessing has been disabled to prevent incorrect predictions."
            )

        # Check C: Severe blur or camera smear preventing reliable feature extraction
        elif quality_meta and quality_meta.get("is_blurry", False) and confidence < 0.75:
            is_valid_food = False
            rejection_reason = "Image too blurry or smeared for reliable produce inspection. Please upload a clear, focused photo."

        # Check D: Extreme darkness or harsh overexposure wash-out
        elif quality_meta and (quality_meta.get("is_too_dark", False) or quality_meta.get("is_overexposed", False)) and confidence < 0.80:
            is_valid_food = False
            rejection_reason = "Image lighting is unsuitable (excessively dark or overexposed with glare). Please provide a well-illuminated photo of the produce."

        return {
            "food_type": clean_name if is_valid_food else "Unrecognized / Not in Database",
            "confidence": confidence if is_valid_food else 0.0,
            "raw_confidence": confidence,
            "top_candidates": top_candidates,
            "bbox": bbox,
            "is_valid_food": is_valid_food,
            "rejection_reason": rejection_reason,
            "entropy": round(entropy, 3),
            "max_logit": round(max_logit, 2)
        }
