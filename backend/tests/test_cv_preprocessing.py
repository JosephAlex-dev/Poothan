"""
Unit & Integration Tests for POOTHAN CV Preprocessing (Stage 2)
Tests:
- ImageValidator (format validation, magic bytes, corruption handling, EXIF handling)
- ImageNormalizer (quality assessment, darkness, overexposure, blur, aspect-ratio resizing)
- ColorSpaceConverter (RGB, BGR, HSV, CIELAB, Grayscale conversions and roundtrips)
"""

import io
import pytest
import numpy as np
from PIL import Image
import cv2
import sys
import os

# Add backend directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.cv.preprocessing import (
    ImageValidator,
    ImageNormalizer,
    ColorSpaceConverter,
    ImageValidationError
)


def create_test_image_bytes(format="JPEG", size=(300, 200), color=(200, 50, 50)):
    """Helper to generate in-memory valid image bytes."""
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


class TestImageValidator:
    def test_valid_jpeg(self):
        raw = create_test_image_bytes("JPEG")
        img, meta = ImageValidator.validate_and_load(raw)
        assert isinstance(img, Image.Image)
        assert meta["mime_type"] == "image/jpeg"
        assert meta["original_dimensions"] == [300, 200]
        assert img.mode == "RGB"

    def test_valid_png(self):
        raw = create_test_image_bytes("PNG")
        img, meta = ImageValidator.validate_and_load(raw)
        assert isinstance(img, Image.Image)
        assert meta["mime_type"] == "image/png"
        assert meta["original_dimensions"] == [300, 200]

    def test_valid_webp(self):
        raw = create_test_image_bytes("WEBP")
        img, meta = ImageValidator.validate_and_load(raw)
        assert isinstance(img, Image.Image)
        assert meta["mime_type"] == "image/webp"

    def test_rgba_to_rgb_conversion(self):
        # Create an RGBA image with transparency
        rgba_img = Image.new("RGBA", (100, 100), (255, 0, 0, 128))
        buf = io.BytesIO()
        rgba_img.save(buf, format="PNG")
        
        img, meta = ImageValidator.validate_and_load(buf.getvalue())
        assert img.mode == "RGB"
        assert meta["original_mode"] == "RGBA"

    def test_corrupt_image_rejection(self):
        # Starts with valid JPEG header then truncates or corrupts
        corrupt_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + b"GARBAGE_NOISE" * 10
        with pytest.raises(ImageValidationError):
            ImageValidator.validate_and_load(corrupt_bytes)

    def test_empty_payload_rejection(self):
        with pytest.raises(ImageValidationError):
            ImageValidator.validate_and_load(b"")

    def test_unsupported_file_rejection(self):
        fake_text = b"This is just a plain text document pretending to be an image."
        with pytest.raises(ImageValidationError):
            ImageValidator.validate_and_load(fake_text)


class TestImageNormalizer:
    def test_normal_image_quality(self):
        # Natural mid-gray image with synthetic texture
        np.random.seed(42)
        normal_arr = np.random.randint(80, 160, (200, 200, 3), dtype=np.uint8)
        diag = ImageNormalizer.assess_quality(normal_arr)
        
        assert not diag["is_too_dark"]
        assert not diag["is_overexposed"]
        assert diag["mean_luminance"] > 50

    def test_dark_image_detection(self):
        # Almost black image
        dark_arr = np.full((100, 100, 3), 15, dtype=np.uint8)
        diag = ImageNormalizer.assess_quality(dark_arr)
        assert diag["is_too_dark"] is True
        assert any("dark" in w.lower() for w in diag["quality_warnings"])

    def test_overexposed_image_detection(self):
        # Saturated white glare
        glare_arr = np.full((100, 100, 3), 245, dtype=np.uint8)
        diag = ImageNormalizer.assess_quality(glare_arr)
        assert diag["is_overexposed"] is True
        assert any("overexposure" in w.lower() for w in diag["quality_warnings"])

    def test_blurry_image_detection(self):
        # Completely uniform flat image has 0 Laplacian variance
        flat_arr = np.full((100, 100, 3), 128, dtype=np.uint8)
        diag = ImageNormalizer.assess_quality(flat_arr)
        assert diag["is_blurry"] is True
        assert diag["laplacian_sharpness"] < 1.0

    def test_aspect_ratio_letterbox_pad(self):
        # Non-square image (400 wide, 200 high) padded into (224, 224)
        wide_img = np.zeros((200, 400, 3), dtype=np.uint8)
        padded, meta = ImageNormalizer.resize_aspect_ratio(wide_img, target_size=(224, 224), mode="pad")
        
        assert padded.shape == (224, 224, 3)
        assert meta["scaled_size"][0] == 224  # Width fills target
        assert meta["scaled_size"][1] == 112  # Height scaled proportionally: 200 * (224/400) = 112
        assert meta["pad_offset"][1] == (224 - 112) // 2

    def test_aspect_ratio_center_crop(self):
        wide_img = np.zeros((200, 400, 3), dtype=np.uint8)
        cropped, meta = ImageNormalizer.resize_aspect_ratio(wide_img, target_size=(224, 224), mode="crop")
        assert cropped.shape == (224, 224, 3)
        assert meta["mode"] == "crop"


class TestColorSpaceConverter:
    def test_rgb_bgr_roundtrip(self):
        orig_rgb = np.array([[[255, 128, 64]]], dtype=np.uint8)
        bgr = ColorSpaceConverter.rgb_to_bgr(orig_rgb)
        # BGR should have Blue as 64 and Red as 255
        assert bgr[0, 0, 0] == 64
        assert bgr[0, 0, 2] == 255
        roundtrip = ColorSpaceConverter.bgr_to_rgb(bgr)
        np.testing.assert_array_equal(orig_rgb, roundtrip)

    def test_rgb_to_hsv_ranges(self):
        # Pure Red in RGB -> Hue in HSV should be 0 (or 180)
        pure_red = np.array([[[255, 0, 0]]], dtype=np.uint8)
        hsv = ColorSpaceConverter.rgb_to_hsv(pure_red)
        hue, sat, val = hsv[0, 0]
        assert hue == 0
        assert sat == 255
        assert val == 255

    def test_rgb_to_lab(self):
        # Pure White in RGB -> L* should be ~255
        pure_white = np.array([[[255, 255, 255]]], dtype=np.uint8)
        lab = ColorSpaceConverter.rgb_to_lab(pure_white)
        l_val = lab[0, 0, 0]
        assert l_val == 255

    def test_rgb_to_gray(self):
        sample = np.full((50, 50, 3), 100, dtype=np.uint8)
        gray = ColorSpaceConverter.rgb_to_gray(sample)
        assert gray.shape == (50, 50)
        assert gray.dtype == np.uint8
        assert gray[0, 0] == 100

    def test_extract_all_spaces(self):
        sample = np.random.randint(0, 255, (30, 30, 3), dtype=np.uint8)
        spaces = ColorSpaceConverter.extract_all_spaces(sample)
        assert set(spaces.keys()) == {"RGB", "BGR", "HSV", "LAB", "GRAY"}
        assert spaces["RGB"].shape == (30, 30, 3)
        assert spaces["GRAY"].shape == (30, 30)
