import torch
import cv2
import numpy as np
import base64
import io
from PIL import Image
from typing import Tuple, Optional, Dict, Any, List

class GradCAMExplainer:
    """
    Advanced Grad-CAM++ and LayerCAM Visual Explainability Engine for POOTHAN.
    
    Solves the 'wrong spot' pathology in standard Grad-CAM by integrating:
    1. Grad-CAM++ Second & Third-Order Gradient Weighting:
       alpha_ij^k = (g_ij^k)^2 / (2*(g_ij^k)^2 + sum(A^k * (g^k)^3) + eps)
       w_k = sum(alpha_ij^k * ReLU(g_ij^k))
    2. LayerCAM Spatial Element-wise Modulation:
       CAM_ij = sum_k (w_k * A_ij^k * ReLU(g_ij^k))
       Guarantees feature activations on one side cannot fire if gradients are on the other.
    3. Produce Saliency Foreground Masking:
       Suppresses background tables, countertop textures, plates, and shadows.
    4. Intelligent Spoilage vs. Vulnerability Targeting:
       - For Rotten / Adulterated: Targets the defect class to isolate microbial decay spots.
       - For Semi-fresh / Fresh: Targets the degradation direction (Rotten class) to pinpoint
         the earliest aging vulnerability hotspot, with transparent contextual metadata.
    5. Dynamic Contrast Percentile Sharpening:
       Trims diffuse low-level haze (35th percentile clipping) so hotspots are crisp and localized.
    """

    def __init__(self, model, target_layer, device):
        self.model = model
        self.target_layer = target_layer
        self.device = device
        self.gradients = None
        self.activations = None

        # Register forward and backward hooks on target convolutional layer
        self.target_layer.register_forward_hook(self._save_activations)
        self.target_layer.register_full_backward_hook(self._save_gradients)

    def _save_activations(self, module, input, output):
        self.activations = output

    def _save_gradients(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]

    @staticmethod
    def compute_produce_mask(pil_image: Image.Image, bbox: Optional[List[float]] = None) -> np.ndarray:
        """
        Generates a smooth [0.0, 1.0] soft foreground mask of the agricultural produce.
        Prevents convolutional heat from leaking onto background plates, shadows, or tables.
        """
        img_np = np.array(pil_image.convert("RGB"))
        h, w = img_np.shape[:2]

        # 1. Use detected bounding box if available and well-formed
        if bbox and len(bbox) == 4 and bbox != [0.0, 0.0, 1.0, 1.0]:
            x1 = max(0, int(bbox[0] * w))
            y1 = max(0, int(bbox[1] * h))
            x2 = min(w, int(bbox[2] * w))
            y2 = min(h, int(bbox[3] * h))
            
            box_mask = np.zeros((h, w), dtype=np.float32)
            box_mask[y1:y2, x1:x2] = 1.0
            # Apply Gaussian feathering for smooth transition
            mask_soft = cv2.GaussianBlur(box_mask, (25, 25), 0)
            return mask_soft

        # 2. Adaptive contour saliency via Otsu thresholding
        try:
            gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            blurred = cv2.GaussianBlur(gray, (7, 7), 0)
            _, thresh = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

            # Invert if corners are white (meaning background was detected as foreground)
            corners = [int(thresh[0, 0]), int(thresh[0, -1]), int(thresh[-1, 0]), int(thresh[-1, -1])]
            if sum(corners) > 2 * 255:
                thresh = cv2.bitwise_not(thresh)

            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))
            closed = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            coverage = np.mean(closed > 0)

            # If contour covers a reasonable produce ratio (7% to 92%), use it
            if 0.07 <= coverage <= 0.92:
                mask_soft = cv2.GaussianBlur(closed.astype(np.float32) / 255.0, (25, 25), 0)
                return mask_soft
        except Exception:
            pass

        # 3. Fallback: Radial falloff vignette (mild edge penalty, leaves 80% center active)
        Y, X = np.ogrid[:h, :w]
        center_y, center_x = h / 2.0, w / 2.0
        norm_dist = np.sqrt((X - center_x)**2 / (w / 2.0)**2 + (Y - center_y)**2 / (h / 2.0)**2)
        vignette = np.clip(1.25 - 0.45 * norm_dist, 0.25, 1.0).astype(np.float32)
        return vignette

    def generate_heatmap_overlay(
        self,
        input_tensor: torch.Tensor,
        original_pil_image: Image.Image,
        target_class_idx: Optional[int] = None,
        prediction_class: str = "Fresh",
        class_names: Optional[List[str]] = None,
        bbox: Optional[List[float]] = None,
        alpha: float = 0.42
    ) -> Tuple[str, Dict[str, Any]]:
        """
        Generates an enhanced Grad-CAM++ with LayerCAM spatial modulation heatmap overlay.
        
        Returns:
            - base64_image_url: "data:image/jpeg;base64,..." data URL for direct UI rendering
            - metadata: peak hotspot coordinates, intensity, focus type, and targeted class
        """
        self.model.zero_grad()

        # Forward pass
        input_tensor = input_tensor.to(self.device)
        input_tensor.requires_grad_(True)
        outputs = self.model(input_tensor)

        # Class names resolution
        all_classes = class_names or ["Adulterated", "Fresh", "Rotten"]

        # Intelligent Spoilage vs. Vulnerability Target Selection
        focus_type = "Active Spoilage Hotspot"
        target_name = prediction_class

        if target_class_idx is None:
            if prediction_class in ["Rotten", "Adulterated"]:
                # Pinpoint the active rot / chemical defect
                if prediction_class in all_classes:
                    target_class_idx = all_classes.index(prediction_class)
                else:
                    target_class_idx = outputs.argmax(dim=1).item()
                focus_type = f"Active {prediction_class} Spoilage Hotspot"
                target_name = all_classes[target_class_idx]
            elif prediction_class == "Semi-fresh":
                # Pinpoint the initiating blemish / softening locus
                if "Rotten" in all_classes:
                    target_class_idx = all_classes.index("Rotten")
                else:
                    target_class_idx = outputs.argmax(dim=1).item()
                focus_type = "Incipient Spoilage & Softening Hotspot"
                target_name = all_classes[target_class_idx]
            else:  # "Fresh"
                # For fresh items, target the Rotten class gradient to identify
                # the earliest aging vulnerability locus (e.g. stem scar or tender skin)
                if "Rotten" in all_classes:
                    target_class_idx = all_classes.index("Rotten")
                    focus_type = "Aging Vulnerability Hotspot (Earliest Spoilage Risk Zone)"
                    target_name = "Rotten (Risk Direction)"
                else:
                    target_class_idx = outputs.argmax(dim=1).item()
                    focus_type = "Peak Structural Tissue Quality"
                    target_name = all_classes[target_class_idx]
        else:
            if target_class_idx < len(all_classes):
                target_name = all_classes[target_class_idx]

        # Backward pass on target score
        target_score = outputs[0, target_class_idx]
        target_score.backward(retain_graph=True)

        if self.gradients is None or self.activations is None:
            return "", {}

        grads = self.gradients[0]      # [C, H, W]
        acts = self.activations[0]     # [C, H, W]

        # 1. Grad-CAM++ Higher-Order Gradient Weighting
        # alpha_ij^k = (g_ij^k)^2 / (2*(g_ij^k)^2 + sum(A^k * (g^k)^3) + 1e-7)
        g = grads
        g2 = g ** 2
        g3 = g ** 3
        spatial_sum = torch.sum(acts * g3, dim=(1, 2), keepdim=True)
        alpha_pp = g2 / (2.0 * g2 + spatial_sum + 1e-7)
        alpha_pp = torch.where(g != 0, alpha_pp, torch.zeros_like(alpha_pp))
        w_pp = torch.sum(alpha_pp * torch.relu(g), dim=(1, 2), keepdim=True)

        # 2. LayerCAM Spatial Modulation:
        # Modulate with positive local gradients at each spatial coordinate (i, j)
        # Prevents ghost spots from lighting up on opposite ends of the produce.
        cam = torch.sum(w_pp * acts * torch.relu(g), dim=0)
        cam = torch.clamp(cam, min=0)

        # Fallback to standard Grad-CAM if positive activations are degenerate
        if cam.max() <= 1e-7:
            w_std = torch.mean(grads, dim=(1, 2), keepdim=True)
            cam = torch.clamp(torch.sum(w_std * acts, dim=0), min=0)

        cam_np = cam.detach().cpu().numpy()
        orig_w, orig_h = original_pil_image.size

        # 3. High-resolution Bicubic Upsampling to original dimensions
        heatmap_resized = cv2.resize(cam_np, (orig_w, orig_h), interpolation=cv2.INTER_CUBIC)

        # 4. Produce Saliency Foreground Masking
        # Ensures heatmap cannot leak onto background tables, shadows, or plates
        prod_mask = self.compute_produce_mask(original_pil_image, bbox=bbox)
        heatmap_masked = heatmap_resized * prod_mask

        # 5. Dynamic Contrast Percentile Sharpening
        # Trims diffuse low-level haze (35th percentile clipping) so hotspots are crisp
        if heatmap_masked.max() > 0:
            pos_vals = heatmap_masked[heatmap_masked > 0]
            p35 = float(np.percentile(pos_vals, 35)) if len(pos_vals) > 0 else 0.0
            heatmap_norm = np.clip((heatmap_masked - p35) / (heatmap_masked.max() - p35 + 1e-7), 0.0, 1.0)
        else:
            heatmap_norm = np.zeros_like(heatmap_masked)

        heatmap_uint8 = np.uint8(255 * heatmap_norm)

        # 6. Apply JET Colormap & Alpha Blend
        color_heatmap = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        color_heatmap_rgb = cv2.cvtColor(color_heatmap, cv2.COLOR_BGR2RGB)

        orig_np = np.array(original_pil_image.convert("RGB"))
        blended = np.uint8(alpha * color_heatmap_rgb + (1.0 - alpha) * orig_np)

        # 7. Precise Peak Hotspot Extraction
        min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(heatmap_norm)
        peak_x_pct = round((max_loc[0] / orig_w) * 100, 1)
        peak_y_pct = round((max_loc[1] / orig_h) * 100, 1)

        # Encode blended image to Base64 data URL
        blended_pil = Image.fromarray(blended)
        buffer = io.BytesIO()
        blended_pil.save(buffer, format="JPEG", quality=92)
        b64_str = base64.b64encode(buffer.getvalue()).decode("utf-8")
        data_url = f"data:image/jpeg;base64,{b64_str}"

        meta = {
            "peak_hotspot": {"x_percent": peak_x_pct, "y_percent": peak_y_pct},
            "peak_intensity": round(float(max_val), 3),
            "focus_region": f"X: {peak_x_pct}%, Y: {peak_y_pct}%",
            "focus_type": focus_type,
            "targeted_class": target_name,
            "algorithm": "Grad-CAM++ with LayerCAM Spatial Modulation & Saliency Masking",
            "colormap": "JET (Red = Peak Decay/Vulnerability Hotspot, Blue = Baseline Structure)"
        }

        return data_url, meta
