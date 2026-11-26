"""Unit test for TokopediaAdapter using real saved HTML fixture."""
from pathlib import Path
from decimal import Decimal
from aps.scraper.adapters.tokopedia import TokopediaAdapter


FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "tokopedia"


def test_tokopedia_adapter_parse_fixture():
    fixture_file = FIXTURES_DIR / "pdp_live_bimoli.html"
    assert fixture_file.exists(), f"Fixture file must exist: {fixture_file}"
    
    html = fixture_file.read_text(encoding="utf-8")
    adapter = TokopediaAdapter()
    
    # Test URL validation
    assert adapter.validate_url("https://www.tokopedia.com/toko/produk-123") is True
    assert adapter.validate_url("https://shopee.co.id/produk-123") is False
    
    # Test Parse
    result = adapter.parse(html, "https://www.tokopedia.com/toko-sembako-mikki/bimoli-2l")
    
    assert "BIMOLI 2 LITER" in result.product_name
    assert result.price_current == Decimal("66990.00")
    assert result.platform_product_id == "103021651335"
    assert result.platform_shop_id == "7494299749856675471"
    assert result.store_name == "toko sembako mikki"
    assert result.stock_status == "IN_STOCK"
    assert result.package_weight_gram == 2000
    assert result.specifications["unit_category"] == "LITER"
    assert result.specifications["unit_quantity"] == 2.0
    print("✅ test_tokopedia_adapter_parse_fixture PASSED!")

if __name__ == "__main__":
    test_tokopedia_adapter_parse_fixture()
