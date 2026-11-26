"""Unit tests for ShopeeAdapter."""
import json
from decimal import Decimal
from pathlib import Path

from aps.scraper.adapters.shopee import ShopeeAdapter

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "shopee"


def test_shopee_validate_url():
    adapter = ShopeeAdapter()
    assert adapter.validate_url("https://shopee.co.id/Beras-Sania-5kg-i.48920194.21873918231") is True
    assert adapter.validate_url("https://shopee.link/abc123xyz") is True
    assert adapter.validate_url("https://tokopedia.com/toko/produk") is False
    assert adapter.validate_url("") is False


def test_shopee_extract_ids():
    adapter = ShopeeAdapter()
    s_id, i_id = adapter.extract_ids_from_url("https://shopee.co.id/Beras-Sania-5kg-i.48920194.21873918231")
    assert s_id == "48920194"
    assert i_id == "21873918231"

    s_id, i_id = adapter.extract_ids_from_url("https://shopee.co.id/product/48920194/21873918231")
    assert s_id == "48920194"
    assert i_id == "21873918231"


def test_shopee_adapter_parse_fixture():
    fixture_path = FIXTURES_DIR / "pdp_live_beras_shopee.json"
    assert fixture_path.exists(), f"Fixture tidak ditemukan: {fixture_path}"

    raw_json = fixture_path.read_text(encoding="utf-8")
    source_url = "https://shopee.co.id/Beras-Sania-Premium-5kg-i.48920194.21873918231"

    adapter = ShopeeAdapter()
    product = adapter.parse(raw_json, source_url)

    # 1. Identitas Produk
    assert "Beras Sania Premium 5kg" in product.product_name
    assert product.marketplace_slug == "shopee"
    assert product.platform_product_id == "21873918231"
    assert product.platform_shop_id == "48920194"
    assert product.brand == "Sania"

    # 2. Harga Bersih & Satuan
    assert product.price_current == Decimal("105000")
    assert product.price_original == Decimal("120000")
    assert product.discount_pct == Decimal("12")
    assert product.specifications["unit_quantity"] == 5.0
    assert product.specifications["unit_category"] == "KG"

    # 3. Penjualan & Rating
    assert product.units_sold == 1850
    assert product.rating == Decimal("4.9")
    assert product.review_count > 1000

    # 4. Profil Toko
    assert product.store_name == "Sania Official Store"
    assert product.store_city == "Kota Jakarta Barat"
    assert product.store_type == "Shopee Mall"

    print("✅ test_shopee_adapter_parse_fixture PASSED!")


def test_shopee_authenticated_cookie_validation():
    # Guest / invalid tokens must fail
    assert ShopeeAdapter.is_authenticated_cookies({}) is False
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "-", "SPC_F": "abc"}) is False
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "same_guest", "SPC_F": "same_guest"}) is False

    # Genuine authenticated tokens pass
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "v1-" + ("x" * 50), "SPC_U": "12345678"}) is True
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "valid_ec_tok", "SPC_U": "987654321"}) is True
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "-", "SPC_ST": "st_" + ("y" * 24)}) is True
    assert ShopeeAdapter.is_authenticated_cookies({"SPC_EC": "-", "SPC_U": "12345678"}) is True


def test_shopee_2026_search_item_normalization():
    adapter = ShopeeAdapter()
    sample_entry = {
        "item_basic": None,
        "itemid": 13398959552,
        "shopid": 509478487,
        "item_card_displayed_asset": {
            "name": "Beras Anak Raja 5kg",
            "image": "id-11134207-8224t-mk2jtme15cle9a",
            "shop_location": "Surabaya",
            "seller_flag": {"name": "PREFERRED_PLUS"},
            "sold_count": {"text": "2RB+ terjual"},
        },
        "item_data": {
            "itemid": 13398959552,
            "shopid": 509478487,
            "item_card_display_price": {
                "price": 9890000000,
                "original_price": 10500000000,
                "discount": 6,
            },
            "item_card_display_sold_count": {
                "historical_sold_count": 2805,
                "historical_sold_count_text": "2RB+ terjual",
            },
            "shop_data": {"shop_name": "Juragan Beras 99"},
            "item_rating": {"rating_star": 4.97, "rating_count": [707, 0, 0, 2, 14, 691]},
            "shopee_verified": True,
        },
    }
    res = adapter._transform_and_filter_item(
        sample_entry,
        kw_lower="beras 5kg",
        is_food_query=True,
        clean_must=[],
        clean_exclude=[],
        clean_cities=[],
        min_price=None,
        max_price=None,
        min_rating=None,
        only_discount=False,
        hide_sachet=False,
        target_unit=None,
    )
    assert res is not None
    assert res["name"] == "Beras Anak Raja 5kg"
    assert res["price_current"] == 98900
    assert res["original_price"] == "Rp 105,000"
    assert res["store_name"] == "Juragan Beras 99"
    assert res["store_city"] == "Surabaya"
    assert res["store_type"] == "Star+ Seller"
    assert res["units_sold"] == 2805
    assert res["review_count"] == 707
    assert res["unit_quantity"] == 5.0
    assert res["unit_category"] == "KG"


def test_shopee_pdp_rating_distribution_from_product_review():
    adapter = ShopeeAdapter()
    pdp_data = {
        "item": {"item_id": 25063018725, "title": "Kopi Bali 250g", "price": 10900000000},
        "product_review": {
            "rating_star": 4.89,
            "rating_count": [100, 1, 1, 2, 6, 90],
            "total_rating_count": 100,
        },
        "shop_detailed": {"name": "Kopi 123", "shop_location": "KOTA BANDUNG"},
    }
    res = adapter._build_pdp_detail_response("https://shopee.co.id/x-i.1.25063018725", "1", "25063018725", pdp_data, None)
    r_info = res["rating_info"]
    assert r_info["score"] == "4.9"
    assert r_info["total_rating"] == 100
    assert r_info["stars"]["5"] == {"count": 90, "pct": 90}
    assert r_info["stars"]["4"] == {"count": 6, "pct": 6}
    assert r_info["stars"]["1"] == {"count": 1, "pct": 1}
    assert "96% Pembeli Puas" in r_info["satisfaction"]
    assert r_info["reviews_note"]

    # Also ignore all-zero rating_count arrays inside get_ratings when product_review has counts
    ratings_with_zeros = {
        "item_rating_summary": {"rating_count": [0, 0, 0, 0, 0, 0], "rating_star": 4.9},
        "ratings": [{"author_username": "buyer1", "rating_star": 5, "comment": "Mantap!"}],
    }
    res2 = adapter._build_pdp_detail_response("https://shopee.co.id/x-i.1.25063018725", "1", "25063018725", pdp_data, ratings_with_zeros)
    assert res2["rating_info"]["stars"]["5"] == {"count": 90, "pct": 90}
    assert len(res2["rating_info"]["reviews"]) == 1
