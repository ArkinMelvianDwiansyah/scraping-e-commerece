"""Unit tests for unit_parser.py (PRD Tahap 0 Task 0.1)."""
from aps.scraper.core.unit_parser import (
    parse_product_size,
    calculate_normalized_price,
    matches_must_include,
    matches_target_unit,
)


def test_weight_kg_detection():
    meta = parse_product_size("Beras Ramos Super 5kg")
    assert meta["unit_category"] == "KG"
    assert meta["unit_quantity"] == 5.0
    assert meta["size_label"] == "5 Kg"


def test_weight_gram_normalized_to_kg():
    # 100g should be normalized to 0.1 KG
    meta = parse_product_size("Biji Kopi Arabika Gayo 100g")
    assert meta["unit_category"] == "KG"
    assert meta["unit_quantity"] == 0.1
    assert meta["size_label"] == "100 Gram"

    # Price per unit test
    price_per_unit, cat, _ = calculate_normalized_price(46999, "Biji Kopi Arabika Gayo 100g")
    assert cat == "KG"
    assert price_per_unit == 469990.0


def test_volume_liter_detection():
    meta = parse_product_size("Minyak Goreng SunCo 2 Liter")
    assert meta["unit_category"] == "LITER"
    assert meta["unit_quantity"] == 2.0
    assert meta["size_label"] == "2 Liter"

    price_per_unit, cat, _ = calculate_normalized_price(38500, "Minyak Goreng SunCo 2 Liter")
    assert cat == "LITER"
    assert price_per_unit == 19250.0


def test_sachet_detection():
    meta = parse_product_size("Kopi Celup Arabika Bali Kintamani Sachet")
    assert meta["is_sachet"] is True


def test_multipack_bundle_detection():
    meta = parse_product_size("Bimoli Minyak Goreng 2x2L Twin Pack")
    assert meta["is_bundle"] is True
    assert meta["unit_category"] == "LITER"
    assert meta["unit_quantity"] == 4.0


def test_matches_must_include_weight_variants():
    assert matches_must_include("Kopi Arabika Gayo 250 gr Biji", ["250g"]) is True
    assert matches_must_include("Kopi Arabika Gayo 250 gram", ["250g"]) is True
    assert matches_must_include("Kopi Arabika Gayo 1000g", ["250g"]) is False
    assert matches_must_include("Kopi Arabika Gayo 250gr", ["arabika", "250g"]) is True
    assert matches_must_include("Kopi Robusta 250gr", ["arabika", "250g"]) is False


def test_matches_target_unit_gram():
    assert matches_target_unit("KG", 0.25, "GRAM") is True
    assert matches_target_unit("KG", 0.5, "GRAM") is True
    assert matches_target_unit("KG", 1.0, "GRAM") is False
    assert matches_target_unit("KG", 1.0, "KG") is True
    assert matches_target_unit("LITER", 0.5, "GRAM") is False
