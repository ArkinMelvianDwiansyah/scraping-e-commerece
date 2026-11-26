"""Unit tests for normalizer and validator."""
from decimal import Decimal
from aps.scraper.core.normalizer import clean_currency_idr, parse_sold_count, normalize_unit
from aps.scraper.core.validator import ProductValidator


def test_clean_currency_idr():
    assert clean_currency_idr("Rp 34.500") == Decimal("34500.00")
    assert clean_currency_idr("Rp1.250.000") == Decimal("1250000.00")
    assert clean_currency_idr("34.500,50") == Decimal("34500.50")
    assert clean_currency_idr("Rp 0") is None
    assert clean_currency_idr("") is None


def test_parse_sold_count():
    assert parse_sold_count("Terjual 1,5 rb+") == 1500
    assert parse_sold_count("Terjual 250") == 250
    assert parse_sold_count("10 rb+ terjual") == 10000
    assert parse_sold_count("") == 0


def test_normalize_unit():
    qty, unit = normalize_unit("Minyak Goreng Pouch 2 Liter")
    assert qty == Decimal("2.00")
    assert unit == "LITER"

    qty, unit = normalize_unit("Minyak Goreng 2000 ml")
    assert qty == Decimal("2.00")
    assert unit == "LITER"

    qty, unit = normalize_unit("Beras Ramos 5 Kg")
    assert qty == Decimal("5.00")
    assert unit == "KG"

    qty, unit = normalize_unit("Bawang Merah 500 gr")
    assert qty == Decimal("0.50")
    assert unit == "KG"


def test_anomaly_detection_tiers():
    avg = Decimal("30000.00")

    # Normal (<25%)
    is_ano, reason, tier = ProductValidator.check_anomaly(Decimal("32000.00"), avg)
    assert not is_ano and tier == 0

    # Tier 1 Warning (>25% but <50%)
    is_ano, reason, tier = ProductValidator.check_anomaly(Decimal("38000.00"), avg)
    assert not is_ano and tier == 1
    assert "WARNING ALERT" in reason

    # Tier 2 Critical (>50%)
    is_ano, reason, tier = ProductValidator.check_anomaly(Decimal("50000.00"), avg)
    assert is_ano and tier == 2
    assert "CRITICAL ANOMALY" in reason
