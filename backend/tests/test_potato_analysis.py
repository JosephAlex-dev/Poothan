import io
import cv2
import numpy as np
from PIL import Image
import pytest
from app.services.analysis_service import (
    inspect_produce_ripening_spotting,
    inspect_potato_condition,
    perform_real_image_analysis
)

def test_potato_never_gets_sugar_freckles():
    """Verify that inspect_produce_ripening_spotting strictly returns False for Potato."""
    # Tan potato with dark spots
    img = np.full((250, 250, 3), (245, 245, 245), dtype=np.uint8)
    cv2.ellipse(img, (125, 125), (80, 55), 0, 0, 360, (180, 140, 90), -1)
    cv2.circle(img, (100, 110), 6, (25, 20, 15), -1)
    cv2.circle(img, (140, 120), 5, (25, 20, 15), -1)
    
    res = inspect_produce_ripening_spotting(img, "Potato")
    assert res["is_ripe_sugar_spots"] is False
    assert res["type"] is None

def test_banana_retains_sugar_spots():
    """Verify that Banana with yellow peel and dark spots still correctly detects sugar spots."""
    img = np.full((300, 300, 3), (245, 245, 245), dtype=np.uint8)
    # Bright yellow peel (Hue ~25, Saturation ~180, Value ~220)
    # in BGR: B=30, G=210, R=240 -> in RGB: R=240, G=210, B=30
    cv2.ellipse(img, (150, 150), (100, 45), 25, 0, 360, (240, 210, 30), -1)
    # Small freckles
    for x, y in [(120, 140), (140, 150), (160, 135), (170, 160)]:
        cv2.circle(img, (x, y), 3, (40, 30, 20), -1)
        
    res = inspect_produce_ripening_spotting(img, "Banana")
    assert res["is_ripe_sugar_spots"] is True
    assert "Sugar Spots" in res["type"]

def test_inspect_potato_condition_sprouted_and_blemished():
    """Verify inspect_potato_condition on potato with black moles and sprouts."""
    img = np.full((300, 300, 3), (245, 245, 245), dtype=np.uint8)
    # Brown/tan potato
    cv2.ellipse(img, (150, 150), (100, 70), 0, 0, 360, (180, 140, 90), -1)
    # Black moles (Rhizoctonia sclerotia)
    cv2.circle(img, (120, 130), 8, (25, 20, 15), -1)
    cv2.circle(img, (170, 140), 6, (20, 15, 10), -1)
    cv2.circle(img, (140, 180), 7, (30, 25, 20), -1)
    # Emerging sprout protrusion sticking out from the tuber edge
    cv2.ellipse(img, (260, 150), (25, 8), 10, 0, 360, (200, 210, 160), -1)

    info = inspect_potato_condition(img)
    assert info["has_sprouts"] is True
    assert info["has_black_moles"] is True
    assert info["primary_condition"] == "Sprouted & Blemished"
    assert info["stage"] == "semi-fresh"
    assert info["shelf_life"] == (1, 3)

def test_inspect_potato_condition_fresh():
    """Verify fresh clean potato is recognized as fresh with optimal shelf life."""
    img = np.full((300, 300, 3), (245, 245, 245), dtype=np.uint8)
    cv2.ellipse(img, (150, 150), (100, 70), 0, 0, 360, (180, 140, 90), -1)

    info = inspect_potato_condition(img)
    assert info["has_sprouts"] is False
    assert info["has_black_moles"] is False
    assert info["has_greening"] is False
    assert info["primary_condition"] == "Fresh"
    assert info["stage"] == "fresh"
    assert info["shelf_life"] == (7, 14)

def test_inspect_potato_condition_greened():
    """Verify light-exposed green potato triggers greening detection."""
    img = np.full((300, 300, 3), (245, 245, 245), dtype=np.uint8)
    cv2.ellipse(img, (150, 150), (100, 70), 0, 0, 360, (180, 140, 90), -1)
    # Green chlorophyll patch
    cv2.ellipse(img, (140, 130), (35, 25), 0, 0, 360, (110, 150, 60), -1)

    info = inspect_potato_condition(img)
    assert info["has_greening"] is True
    assert info["green_pct"] >= 2.0
