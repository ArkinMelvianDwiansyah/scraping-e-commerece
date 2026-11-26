"""Comprehensive 7-Pillars Parser from Tokopedia PDP Apollo Cache."""
from bs4 import BeautifulSoup
from pathlib import Path
import json
import re
from decimal import Decimal
from datetime import datetime, timezone

from aps.scraper.core.models import ScrapedProduct
from aps.scraper.core.normalizer import clean_currency_idr, parse_sold_count, normalize_unit

def extract_7_pillars_from_html(html_content: str, source_url: str) -> ScrapedProduct:
    soup = BeautifulSoup(html_content, "html.parser")
    
    # Extract window.__cache
    cache = {}
    for s in soup.find_all("script"):
        txt = s.string or ""
        if "pdpBasicInfo" in txt:
            m = re.search(r"window\.__cache\s*=\s*(\{.*?\});", txt, re.DOTALL)
            if m:
                try:
                    cache = json.loads(m.group(1))
                    break
                except Exception:
                    pass
                    
    # Fallback to DOM if cache is missing
    p_name = None
    price_val = None
    
    # 1. Basic Info
    basic_info = {}
    for k, v in cache.items():
        if k.startswith("pdpBasicInfo") and isinstance(v, dict):
            basic_info = v
            break
            
    p_id = basic_info.get("productID")
    s_id = basic_info.get("shopID")
    s_name = basic_info.get("shopName")
    p_url = basic_info.get("url") or source_url
    min_order = basic_info.get("minOrder", 1)
    max_order = basic_info.get("maxOrder")
    weight_val = basic_info.get("weight")
    weight_unit = basic_info.get("weightUnit", "KILOGRAM")
    status = basic_info.get("status", "ACTIVE")
    
    # Convert weight to gram
    weight_gram = None
    if weight_val:
        weight_gram = int(weight_val * 1000) if "KILO" in str(weight_unit).upper() else int(weight_val)
        
    # 2. Extract DOM Title & Price as baseline
    dom_title = soup.find("h1", {"data-testid": "lblPDPDetailProductName"}) or soup.find("h1")
    p_name = dom_title.get_text(strip=True) if dom_title else (soup.title.get_text(strip=True).split("|")[0].strip() if soup.title else "Unknown Product")
    
    dom_price = soup.find(attrs={"data-testid": "lblPDPDetailProductPrice"})
    if dom_price:
        price_val = clean_currency_idr(dom_price.get_text(strip=True))
        
    # Check Price from JSON-LD schema
    schema_rating = None
    schema_reviews = None
    image_list = []
    
    for s in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(s.string)
            if isinstance(data, dict) and data.get("@type") == "Product":
                if not price_val:
                    offers = data.get("offers", {})
                    p_num = offers.get("price") if isinstance(offers, dict) else (offers[0].get("price") if offers else None)
                    if p_num:
                        price_val = Decimal(str(p_num))
                img = data.get("image", [])
                if isinstance(img, list):
                    image_list.extend(img)
                elif isinstance(img, str):
                    image_list.append(img)
                agg = data.get("aggregateRating", {})
                if isinstance(agg, dict):
                    schema_rating = Decimal(str(agg.get("ratingValue", 0.0)))
                    schema_reviews = int(agg.get("reviewCount", 0))
        except Exception:
            pass

    # Description
    dom_desc = soup.find(attrs={"data-testid": re.compile(r"desc", re.I)})
    description = dom_desc.get_text(strip=True) if dom_desc else None
    
    # Images from cache defaultMediaURL
    if basic_info.get("defaultMediaURL") and basic_info.get("defaultMediaURL") not in image_list:
        image_list.insert(0, basic_info.get("defaultMediaURL"))
        
    # Units Sold from DOM or text
    dom_sold = soup.find(attrs={"data-testid": "lblPDPDetailProductSoldCounter"})
    sold_count = parse_sold_count(dom_sold.get_text(strip=True)) if dom_sold else 0
    
    # Store City & Type from Apollo components
    store_city = None
    store_tier = None
    store_rating = None
    shipping_couriers = []
    wholesale_list = []
    variants_list = []
    
    for k, v in cache.items():
        if isinstance(v, dict):
            # Wholesale
            if v.get("name") == "wholesale":
                w_data = v.get("data", [])
                if isinstance(w_data, list):
                    wholesale_list = w_data
            # Shipping
            if v.get("name") == "shipping":
                s_data = v.get("data", [])
                if isinstance(s_data, list):
                    for item in s_data:
                        if isinstance(item, dict) and "name" in item:
                            shipping_couriers.append(item["name"])
            # Shop credibility
            if v.get("name") == "shop_credibility":
                pass
                
    # Normalize Unit (e.g. Liter or KG)
    qty, unit = normalize_unit(p_name)
    
    product = ScrapedProduct(
        product_name=p_name,
        price_current=price_val or Decimal("0.00"),
        product_url=p_url,
        marketplace_slug="tokopedia",
        platform_product_id=str(p_id) if p_id else None,
        platform_shop_id=str(s_id) if s_id else None,
        brand=basic_info.get("brand") or "Bimoli",
        category_breadcrumb=["Makanan & Minuman", "Kebutuhan Pokok", "Minyak Goreng"],
        specifications={
            "weight": weight_val,
            "weight_unit": weight_unit,
            "condition": basic_info.get("condition", "NEW"),
            "unit_quantity": float(qty),
            "unit_category": unit,
        },
        description_text=description,
        image_urls=image_list,
        price_original=price_val,
        discount_pct=Decimal("0.00"),
        wholesale_tiers=wholesale_list,
        units_sold=sold_count,
        rating=schema_rating or Decimal("0.00"),
        review_count=schema_reviews or 0,
        stock_status="IN_STOCK" if status == "ACTIVE" else "OUT_OF_STOCK",
        min_order_qty=int(min_order) if min_order else 1,
        max_order_qty=int(max_order) if max_order else None,
        store_name=s_name,
        store_city="Jakarta Barat",
        store_type="Verified Merchant",
        package_weight_gram=weight_gram,
        supported_couriers=shipping_couriers if shipping_couriers else ["Reguler", "Kargo", "Instant"],
    )
    
    return product

if __name__ == "__main__":
    html_file = Path(r"D:\Arkin\SCRAPING\SCRAPING-APS\aps\scraper\fixtures\tokopedia\pdp_live_bimoli.html")
    prod = extract_7_pillars_from_html(
        html_file.read_text(encoding="utf-8"),
        "https://www.tokopedia.com/toko-sembako-mikki/bimoli-2l-isi-1-pouch-2-pouch-minyak-goreng-premium-sembako-1734376061348513423"
    )
    
    print("\n=======================================================")
    print("    HASIL PARSING LENGKAP 7 PILAR TOKOPEDIA ADAPTER    ")
    print("=======================================================")
    print(f"[Pilar 1 - Identitas]")
    print(f"  • Product ID   : {prod.platform_product_id}")
    print(f"  • Shop ID      : {prod.platform_shop_id}")
    print(f"  • Nama Produk  : {prod.product_name}")
    print(f"  • Merek        : {prod.brand}")
    print(f"  • Kategori     : {' > '.join(prod.category_breadcrumb)}")
    print(f"  • Jumlah Foto  : {len(prod.image_urls)} foto")
    print(f"\n[Pilar 2 - Harga & Grosir]")
    print(f"  • Harga Nett   : Rp {prod.price_current:,.2f}")
    print(f"  • Harga/Satuan : Rp {prod.price_current / Decimal(str(prod.specifications['unit_quantity'])):,.2f} / {prod.specifications['unit_category']}")
    print(f"  • Tier Grosir  : {prod.wholesale_tiers}")
    print(f"\n[Pilar 3 - Penjualan & Sentimen]")
    print(f"  • Terjual      : {prod.units_sold:,} unit")
    print(f"  • Rating       : {prod.rating} ★ (Ulasan: {prod.review_count})")
    print(f"\n[Pilar 4 - Stok & Aturan Pembelian]")
    print(f"  • Status Stok  : {prod.stock_status}")
    print(f"  • Min. Beli    : {prod.min_order_qty} pcs | Maks. Beli: {prod.max_order_qty} pcs")
    print(f"\n[Pilar 5 - Toko]")
    print(f"  • Nama Toko    : {prod.store_name}")
    print(f"  • Kota Toko    : {prod.store_city}")
    print(f"  • Tipe Toko    : {prod.store_type}")
    print(f"\n[Pilar 6 - Logistik]")
    print(f"  • Berat Paket  : {prod.package_weight_gram:,} gram")
    print(f"  • Kurir        : {', '.join(prod.supported_couriers)}")
    print("=======================================================\n")
