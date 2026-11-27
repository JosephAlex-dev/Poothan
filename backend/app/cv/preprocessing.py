"""
POOTHAN — Computer Vision Pipeline: Image Preprocessing, Validation & Normalization Module
Adheres to Part 2 of the Computer Vision Implementation Specification.

Provides:
- 2.1: Image Input Validation (MIME, magic bytes, decompression bomb, EXIF transpose)
- 2.2: Image Normalization & Quality Checks (Aspect-ratio resize, darkness, glare, blur)
- 2.3: Color-Space Conversion (RGB, BGR, HSV, CIELAB, Grayscale) with comprehensive documentation
"""

import io
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageStat
from typing import Tuple, Dict, Any, Optional, Union
import logging

logger = logging.getLogger("poothan.cv.preprocessing")

# Maximum decoded pixel count to prevent decompression bomb attacks (e.g. 50 Megapixels)
MAX_DECODED_PIXELS = 50_000_000
Image.MAX_IMAGE_PIXELS = MAX_DECODED_PIXELS

# File size limits (bytes)
MAX_FILE_BYTES = 25 * 1024 * 1024  # 25 MB
MIN_FILE_BYTES = 64                # Minimal valid image header size

# Supported Magic Signatures (First 4-12 bytes)
MAGIC_SIGNATURES = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"RIFF": "image/webp", # WebP starts with RIFF....WEBP
}

SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageValidationError(ValueError):
    """Raised when an image payload fails integrity or safety validation."""
    pass


class ImageQualityWarning(UserWarning):
    """Raised or logged when an image exhibits poor lighting, blur, or extreme dimensions."""
    pass


# ==============================================================================
# PART 2.1: Image Input Validation
# ==============================================================================

class ImageValidator:
    """
    Validates raw byte payloads before memory decoding or neural processing.
    Never trusts client-supplied MIME types, file names, or extensions.
    """

    @staticmethod
    def identify_magic_type(raw_bytes: bytes) -> Optional[str]:
        """
        Inspects leading file signature magic bytes to identify true file type.
        """
        if len(raw_bytes) < 12:
            return None
        
        # Check JPEG
        if raw_bytes.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        # Check PNG
        if raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        # Check WebP (RIFF + WEBP)
        if raw_bytes.startswith(b"RIFF") and raw_bytes[8:12] == b"WEBP":
            return "image/webp"
            
        return None

    @classmethod
    def validate_and_load(
        cls, 
        image_input: Union[bytes, io.BytesIO], 
        max_dimension: int = 8192
    ) -> Tuple[Image.Image, Dict[str, Any]]:
        """
        Validates the raw image payload and loads it into a standardized RGB PIL Image.
        Handles EXIF orientation and guarantees RGB 8-bit depth.
        
        Returns:
            (pil_image_rgb, metadata_dict)
        """
        # 1. Normalize input to bytes
        if isinstance(image_input, io.BytesIO):
            image_input.seek(0)
            raw_bytes = image_input.read()
        elif isinstance(image_input, (bytes, bytearray)):
            raw_bytes = bytes(image_input)
        else:
            raise ImageValidationError(f"Unsupported image input type: {type(image_input)}")

        file_size = len(raw_bytes)
        if file_size < MIN_FILE_BYTES:
            raise ImageValidationError("Uploaded image is empty or smaller than minimum valid header size.")
        if file_size > MAX_FILE_BYTES:
            raise ImageValidationError(f"Image file size ({file_size / (1024*1024):.1f} MB) exceeds maximum allowed limit (25 MB).")

        # 2. Inspect true magic bytes
        magic_mime = cls.identify_magic_type(raw_bytes)
        if magic_mime is None:
            raise ImageValidationError("Unsupported or unrecognized file format. Only authentic JPEG, PNG, and WebP images are permitted.")

        # 3. Safe PIL decode & integrity verification
        try:
            byte_stream = io.BytesIO(raw_bytes)
            with Image.open(byte_stream) as raw_img:
                format_detected = raw_img.format
                if format_detected not in SUPPORTED_FORMATS:
                    raise ImageValidationError(f"Detected internal format '{format_detected}' is not supported.")
                
                # Verify internal structure against corruption
                raw_img.verify()
        except Exception as e:
            raise ImageValidationError(f"Corrupted or malformed image payload: {e}")

        # 4. Reopen for pixel data extraction (verify closes stream in PIL)
        byte_stream.seek(0)
        try:
            pil_img = Image.open(byte_stream)
            orig_format = pil_img.format
            orig_mode = pil_img.mode
            orig_w, orig_h = pil_img.size

            # Check maximum pixel dimension constraints
            if orig_w > max_dimension or orig_h > max_dimension:
                raise ImageValidationError(f"Image dimensions ({orig_w}x{orig_h}) exceed allowable limit ({max_dimension}px).")

            # 5. Correct EXIF Orientation (smartphones often store rotated photos with EXIF tags)
            exif_transposed = False
            try:
                transposed_img = ImageOps.exif_transpose(pil_img)
                if transposed_img is not None:
                    if transposed_img.size != (orig_w, orig_h):
                        exif_transposed = True
                    pil_img = transposed_img
            except Exception as exif_err:
                logger.debug(f"EXIF transposition skipped: {exif_err}")

            # 6. Standardize color channels to clean RGB (converts RGBA, Grayscale, CMYK, Palette)
            if pil_img.mode != "RGB":
                # Convert RGBA with transparent alpha into white-background RGB
                if pil_img.mode == "RGBA":
                    bg = Image.new("RGB", pil_img.size, (255, 255, 255))
                    bg.paste(pil_img, mask=pil_img.split()[3])
                    pil_img = bg
                else:
                    pil_img = pil_img.convert("RGB")

            final_w, final_h = pil_img.size

        except ImageValidationError:
            raise
        except Exception as e:
            raise ImageValidationError(f"Failed to decode image data into memory: {e}")

        metadata = {
            "mime_type": magic_mime,
            "original_format": orig_format,
            "original_mode": orig_mode,
            "original_dimensions": [orig_w, orig_h],
            "final_dimensions": [final_w, final_h],
            "file_size_bytes": file_size,
            "exif_transposed": exif_transposed
        }

        return pil_img, metadata


# ==============================================================================
# PART 2.2: Image Normalization & Quality Checks
# ==============================================================================

class ImageNormalizer:
    """
    Computes objective image quality diagnostics (darkness, overexposure, blur, resolution)
    and executes aspect-ratio preserving resizing with optional padding.
    """

    @staticmethod
    def assess_quality(img_rgb_np: np.ndarray) -> Dict[str, Any]:
        """
        Assesses photometric and geometric quality indicators on an RGB NumPy array.
        
        Metrics:
        - Mean luminance / brightness [0, 255]
        - Darkness flag (mean luminance < 32.0)
        - Overexposure / Glare flag (mean luminance > 225.0 or > 15% saturated pixels)
        - Sharpness via Laplacian variance
        - Severe blur flag (Laplacian variance < 18.0)
        - Low resolution flag (min dimension < 224px)
        """
        h, w = img_rgb_np.shape[:2]
        gray = cv2.cvtColor(img_rgb_np, cv2.COLOR_RGB2GRAY)

        # 1. Luminance & Exposure Statistics
        mean_luminance = float(np.mean(gray))
        std_luminance = float(np.std(gray))
        
        # Saturated highlight pixels (> 250) indicating harsh specular reflection
        saturated_pixels = int(np.sum(gray >= 250))
        total_pixels = h * w
        saturation_ratio = float(saturated_pixels / total_pixels) if total_pixels > 0 else 0.0

        is_too_dark = mean_luminance < 32.0
        is_overexposed = mean_luminance > 225.0 or saturation_ratio > 0.15

        # 2. Sharpness & Blur via Laplacian Operator Variance
        laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        is_blurry = laplacian_var < 18.0

        # 3. Geometric Scale
        min_dim = min(h, w)
        is_low_res = min_dim < 224

        warnings = []
        if is_too_dark:
            warnings.append("Image is excessively dark; low illumination may degrade surface color analysis.")
        if is_overexposed:
            warnings.append("Image exhibits heavy overexposure or specular glare wash-out.")
        if is_blurry:
            warnings.append("Image is blurry (camera shake or defocus detected); texture analysis may be degraded.")
        if is_low_res:
            warnings.append("Image resolution is below optimal feature extraction threshold (224px).")

        return {
            "dimensions": [w, h],
            "mean_luminance": round(mean_luminance, 2),
            "std_luminance": round(std_luminance, 2),
            "saturation_ratio": round(saturation_ratio, 4),
            "laplacian_sharpness": round(laplacian_var, 2),
            "is_too_dark": is_too_dark,
            "is_overexposed": is_overexposed,
            "is_blurry": is_blurry,
            "is_low_res": is_low_res,
            "quality_warnings": warnings
        }

    @staticmethod
    def resize_aspect_ratio(
        img_rgb_np: np.ndarray, 
        target_size: Tuple[int, int] = (224, 224),
        mode: str = "pad",
        pad_color: Tuple[int, int, int] = (255, 255, 255)
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Resizes an image while strictly preserving aspect ratio.
        
        Args:
            img_rgb_np: RGB image array of shape (H, W, 3)
            target_size: (target_width, target_height)
            mode: 'pad' (letterbox with background color), 'crop' (center crop), or 'fit' (resize shortest edge)
            pad_color: (R, G, B) fill color for letterboxing
            
        Returns:
            (processed_rgb_np, transform_metadata)
        """
        orig_h, orig_w = img_rgb_np.shape[:2]
        target_w, target_h = target_size

        if mode == "fit":
            # Scale so longest edge equals target, without padding
            scale = min(target_w / orig_w, target_h / orig_h)
            new_w = max(1, int(orig_w * scale))
            new_h = max(1, int(orig_h * scale))
            resized = cv2.resize(img_rgb_np, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            return resized, {"scale": scale, "mode": "fit", "output_dimensions": [new_w, new_h]}

        elif mode == "crop":
            # Scale so shortest edge matches target, then center crop
            scale = max(target_w / orig_w, target_h / orig_h)
            scaled_w = max(1, int(orig_w * scale))
            scaled_h = max(1, int(orig_h * scale))
            scaled = cv2.resize(img_rgb_np, (scaled_w, scaled_h), interpolation=cv2.INTER_LANCZOS4)
            
            start_x = (scaled_w - target_w) // 2
            start_y = (scaled_h - target_h) // 2
            cropped = scaled[start_y:start_y + target_h, start_x:start_x + target_w]
            return cropped, {"scale": scale, "crop_box": [start_x, start_y, target_w, target_h], "mode": "crop"}

        else: # "pad" (Letterbox)
            scale = min(target_w / orig_w, target_h / orig_h)
            new_w = max(1, int(orig_w * scale))
            new_h = max(1, int(orig_h * scale))
            resized = cv2.resize(img_rgb_np, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)

            # Create canvas
            canvas = np.full((target_h, target_w, 3), pad_color, dtype=np.uint8)
            pad_x = (target_w - new_w) // 2
            pad_y = (target_h - new_h) // 2
            canvas[pad_y:pad_y + new_h, pad_x:pad_x + new_w] = resized

            return canvas, {
                "scale": scale,
                "pad_offset": [pad_x, pad_y],
                "scaled_size": [new_w, new_h],
                "mode": "pad"
            }

    @staticmethod
    def gray_world_white_balance(img_rgb_np: np.ndarray) -> np.ndarray:
        """
        Optional Gray-World illumination correction.
        Adjusts channel gains based on the assumption that the average scene reflectance is neutral gray.
        Carefully clipped to avoid producing artificial defects.
        """
        img_float = img_rgb_np.astype(np.float32)
        mean_r = np.mean(img_float[:, :, 0])
        mean_g = np.mean(img_float[:, :, 1])
        mean_b = np.mean(img_float[:, :, 2])

        mean_gray = (mean_r + mean_g + mean_b) / 3.0
        if mean_r == 0 or mean_g == 0 or mean_b == 0:
            return img_rgb_np

        # Compute gains, bounded within [0.75, 1.30] to prevent chromatic distortion
        gain_r = np.clip(mean_gray / mean_r, 0.75, 1.30)
        gain_g = np.clip(mean_gray / mean_g, 0.75, 1.30)
        gain_b = np.clip(mean_gray / mean_b, 0.75, 1.30)

        balanced = np.empty_like(img_float)
        balanced[:, :, 0] = np.clip(img_float[:, :, 0] * gain_r, 0, 255)
        balanced[:, :, 1] = np.clip(img_float[:, :, 1] * gain_g, 0, 255)
        balanced[:, :, 2] = np.clip(img_float[:, :, 2] * gain_b, 0, 255)

        return balanced.astype(np.uint8)


# ==============================================================================
# PART 2.3: Color-Space Conversion & Scientific Role Mapping
# ==============================================================================

class ColorSpaceConverter:
    """
    Modular color-space conversion utility for POOTHAN.
    
    Domain Roles of Supported Color Spaces:
    --------------------------------------
    1. RGB (Red, Green, Blue):
       - Default human visual representation and standard input for deep learning backbones (PyTorch).
       - Channel values: [0, 255] for R, G, B.
       
    2. OpenCV BGR (Blue, Green, Red):
       - Internal standard for OpenCV image I/O, morphology, and classic filtering algorithms.
       - Channel values: [0, 255] for B, G, R.
       
    3. HSV (Hue, Saturation, Value):
       - Essential for color segmentation and ripening analysis.
       - Decouples chromaticity (Hue) from illumination (Value).
       - OpenCV ranges:
         * Hue: [0, 179] representing angles [0°, 360°] (circular variable: red spans 170-179 and 0-10).
         * Saturation: [0, 255] (purity of color; low = pale/dull, high = vivid).
         * Value: [0, 255] (perceived brightness).
         
    4. CIELAB / Lab (Luminance, a*, b*):
       - Perceptually uniform color space where Euclidean distance approximates human color perception.
       - L* (0 to 255 in 8-bit, or 0 to 100): Perceived lightness.
       - a* (0 to 255, 128 = neutral): Green (-) to Magenta (+).
       - b* (0 to 255, 128 = neutral): Blue (-) to Yellow (+).
       - Used for CLAHE contrast enhancement without hue shifts, and Delta-E color difference formulas.
       
    5. Grayscale (Intensity):
       - Single-channel luminance representation: Y = 0.299*R + 0.587*G + 0.114*B.
       - Used for Laplacian sharpness evaluation, Otsu thresholding, Canny edges, LBP, and GLCM texture.
    """

    @staticmethod
    def rgb_to_bgr(rgb_np: np.ndarray) -> np.ndarray:
        """Converts RGB array to OpenCV BGR array."""
        return cv2.cvtColor(rgb_np, cv2.COLOR_RGB2BGR)

    @staticmethod
    def bgr_to_rgb(bgr_np: np.ndarray) -> np.ndarray:
        """Converts OpenCV BGR array to standard RGB array."""
        return cv2.cvtColor(bgr_np, cv2.COLOR_BGR2RGB)

    @staticmethod
    def rgb_to_hsv(rgb_np: np.ndarray) -> np.ndarray:
        """
        Converts RGB array to HSV.
        Output: H in [0, 179], S in [0, 255], V in [0, 255].
        """
        return cv2.cvtColor(rgb_np, cv2.COLOR_RGB2HSV)

    @staticmethod
    def hsv_to_rgb(hsv_np: np.ndarray) -> np.ndarray:
        """Converts HSV array back to standard RGB."""
        return cv2.cvtColor(hsv_np, cv2.COLOR_HSV2RGB)

    @staticmethod
    def rgb_to_lab(rgb_np: np.ndarray) -> np.ndarray:
        """
        Converts RGB array to CIE L*a*b*.
        Output in 8-bit: L* in [0, 255], a* in [0, 255], b* in [0, 255].
        """
        return cv2.cvtColor(rgb_np, cv2.COLOR_RGB2LAB)

    @staticmethod
    def lab_to_rgb(lab_np: np.ndarray) -> np.ndarray:
        """Converts CIE L*a*b* array back to standard RGB."""
        return cv2.cvtColor(lab_np, cv2.COLOR_LAB2RGB)

    @staticmethod
    def rgb_to_gray(rgb_np: np.ndarray) -> np.ndarray:
        """Converts RGB array to 8-bit single-channel Grayscale."""
        return cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY)

    @staticmethod
    def extract_all_spaces(rgb_np: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Extracts all 5 canonical color spaces from a single RGB input array.
        Returns a dictionary: {'RGB': ..., 'BGR': ..., 'HSV': ..., 'LAB': ..., 'GRAY': ...}
        """
        return {
            "RGB": rgb_np,
            "BGR": cv2.cvtColor(rgb_np, cv2.COLOR_RGB2BGR),
            "HSV": cv2.cvtColor(rgb_np, cv2.COLOR_RGB2HSV),
            "LAB": cv2.cvtColor(rgb_np, cv2.COLOR_RGB2LAB),
            "GRAY": cv2.cvtColor(rgb_np, cv2.COLOR_RGB2GRAY)
        }
