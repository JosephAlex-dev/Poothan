import cv2
import numpy as np
import io
from PIL import Image
from typing import Tuple, Dict, Any

from app.cv.preprocessing import ImageValidator, ImageNormalizer, ImageValidationError

class ImageEnhancer:
    """
    State-of-the-art Pre-processing and Image Enhancement pipeline for POOTHAN.
    
    Upgrades:
    1. EXIF auto-rotation and format verification.
    2. Adaptive Smart Upscaling (Lanczos-4) for low-res budget sensors (< 448px).
    3. Lighting Color-Cast Calibration (Gray-World White Balance) to neutralize yellow/blue room casts.
    4. Edge-Preserving Bilateral Denoising to eliminate sensor noise without softening mold/spoilage edges.
    5. Photometric Contrast Restoration (CLAHE in LAB color space) to recover details hidden by fog or harsh glare.
    6. Controlled Unsharp Masking for camera motion deblurring without ringing artifacts.
    7. Quantitative Quality Diagnostics (Laplacian sharpness, illumination, skin-tone ratio).
    """

    @staticmethod
    def _apply_white_balance(img_rgb: np.ndarray) -> Tuple[np.ndarray, bool]:
        """
        Applies a bounded Gray-World color constancy algorithm to correct ambient color casts
        (e.g., tungsten warm yellow bulbs or cold blue fluorescents).
        """
        r, g, b = cv2.split(img_rgb)
        mean_r = float(np.mean(r))
        mean_g = float(np.mean(g))
        mean_b = float(np.mean(b))
        
        # Guard against pitch black or saturated frames
        if mean_r < 15 or mean_g < 15 or mean_b < 15:
            return img_rgb, False

        mean_gray = (mean_r + mean_g + mean_b) / 3.0
        
        # Calculate scaling coefficients bounded within [0.75, 1.35] to avoid unnatural over-correction
        scale_r = float(np.clip(mean_gray / mean_r, 0.75, 1.35))
        scale_g = float(np.clip(mean_gray / mean_g, 0.75, 1.35))
        scale_b = float(np.clip(mean_gray / mean_b, 0.75, 1.35))
        
        # Only apply if noticeable color imbalance exists (> 6% deviation)
        if abs(scale_r - 1.0) > 0.06 or abs(scale_b - 1.0) > 0.06:
            r_corr = np.clip(r * scale_r, 0, 255).astype(np.uint8)
            g_corr = np.clip(g * scale_g, 0, 255).astype(np.uint8)
            b_corr = np.clip(b * scale_b, 0, 255).astype(np.uint8)
            return cv2.merge([r_corr, g_corr, b_corr]), True
            
        return img_rgb, False

    @staticmethod
    def enhance(image_bytes: bytes) -> Tuple[bytes, Dict[str, Any]]:
        # 1. Validate payload and load with EXIF orientation correction
        try:
            pil_img, load_meta = ImageValidator.validate_and_load(image_bytes)
            img_rgb = np.array(pil_img)
        except ImageValidationError as e:
            raise ValueError(f"Image validation failed: {e}")
        except Exception as e:
            raise ValueError(f"Failed to decode image bytes: {e}")

        orig_h, orig_w = img_rgb.shape[:2]
        enhancements_applied = []
        upscaled = False

        # 2. Resolution Normalization & High-Fidelity Upscaling
        min_dim = min(orig_h, orig_w)
        max_dim = max(orig_h, orig_w)
        processed_rgb = img_rgb

        # Cap huge smartphone photos (> 1024px) down to 1024px for sub-50ms inference
        if max_dim > 1024:
            scale_factor = 1024.0 / max_dim
            new_w = int(orig_w * scale_factor)
            new_h = int(orig_h * scale_factor)
            processed_rgb = cv2.resize(
                processed_rgb,
                (new_w, new_h),
                interpolation=cv2.INTER_AREA
            )
            enhancements_applied.append(f"Resized for optimal inference ({orig_w}x{orig_h} -> {new_w}x{new_h})")
            orig_h, orig_w = new_h, new_w
            min_dim = min(orig_h, orig_w)

        # Upscale tiny low-res sensors to at least 448px using Lanczos-4 windowed sinc interpolation
        if min_dim < 448:
            scale_factor = 448.0 / min_dim
            new_w = int(orig_w * scale_factor)
            new_h = int(orig_h * scale_factor)
            processed_rgb = cv2.resize(
                processed_rgb, 
                (new_w, new_h), 
                interpolation=cv2.INTER_LANCZOS4
            )
            upscaled = True
            enhancements_applied.append(f"Lanczos-4 Super-Res Upscaled ({orig_w}x{orig_h} -> {new_w}x{new_h})")

        # 3. Ambient Lighting & Color-Cast Correction (Gray-World)
        wb_rgb, wb_applied = ImageEnhancer._apply_white_balance(processed_rgb)
        if wb_applied:
            processed_rgb = wb_rgb
            enhancements_applied.append("Ambient Color-Cast Calibrated (Gray-World)")

        # 4. Measure Raw Sharpness (Laplacian variance on luminance)
        gray_raw = cv2.cvtColor(processed_rgb, cv2.COLOR_RGB2GRAY)
        raw_sharpness = float(cv2.Laplacian(gray_raw, cv2.CV_64F).var())

        # 5. Edge-Preserving Bilateral Denoising
        # Smooths compression block artifacts and grain while keeping spoilage margins crisp
        denoised_rgb = cv2.bilateralFilter(processed_rgb, d=5, sigmaColor=25, sigmaSpace=25)
        enhancements_applied.append("Bilateral Edge-Preserving Denoised")

        # 6. Lens Smear & Fog/Haze Reduction via CLAHE in LAB color space
        # CLAHE operates strictly on the L (luminance) channel to avoid changing biological skin pigment
        lab = cv2.cvtColor(denoised_rgb, cv2.COLOR_RGB2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l_clahe = clahe.apply(l_channel)
        lab_enhanced = cv2.merge((l_clahe, a_channel, b_channel))
        contrast_restored = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2RGB)
        enhancements_applied.append("Lens Smear & Haze Removed (LAB CLAHE)")

        # 7. Adaptive Deblurring & Controlled Unsharp Masking
        # Compensates for slight hand shake and soft lens focus
        gaussian_blur = cv2.GaussianBlur(contrast_restored, (0, 0), sigmaX=1.0)
        sharpened_rgb = cv2.addWeighted(contrast_restored, 1.25, gaussian_blur, -0.25, 0)
        enhancements_applied.append("Adaptive Unsharp Mask Deblurred")

        # 8. Measure Enhanced Sharpness
        gray_enhanced = cv2.cvtColor(sharpened_rgb, cv2.COLOR_RGB2GRAY)
        enhanced_sharpness = float(cv2.Laplacian(gray_enhanced, cv2.CV_64F).var())
        is_severely_blurry = enhanced_sharpness < 18.0

        # 9. Non-Food Skin Tone Ratio Estimation in YCrCb color space
        ycrcb = cv2.cvtColor(sharpened_rgb, cv2.COLOR_RGB2YCrCb)
        skin_mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
        skin_pixels = int(np.sum(skin_mask > 0))
        total_pixels = sharpened_rgb.shape[0] * sharpened_rgb.shape[1]
        skin_ratio = float(skin_pixels / total_pixels) if total_pixels > 0 else 0.0

        # Encode back to high-quality JPEG bytes (quality=95)
        enhanced_pil = Image.fromarray(sharpened_rgb)
        out_buf = io.BytesIO()
        enhanced_pil.save(out_buf, format="JPEG", quality=95)
        enhanced_bytes = out_buf.getvalue()

        # Quality diagnostics from ImageNormalizer
        quality_diag = ImageNormalizer.assess_quality(sharpened_rgb)

        metadata = {
            "upscaled": upscaled,
            "original_dimensions": [orig_w, orig_h],
            "enhanced_dimensions": [sharpened_rgb.shape[1], sharpened_rgb.shape[0]],
            "raw_sharpness": round(raw_sharpness, 2),
            "enhanced_sharpness": round(enhanced_sharpness, 2),
            "is_blurry": quality_diag["is_blurry"],
            "is_too_dark": quality_diag["is_too_dark"],
            "is_overexposed": quality_diag["is_overexposed"],
            "skin_ratio": round(skin_ratio, 3),
            "quality_warnings": quality_diag["quality_warnings"],
            "enhancements": enhancements_applied
        }

        return enhanced_bytes, metadata
