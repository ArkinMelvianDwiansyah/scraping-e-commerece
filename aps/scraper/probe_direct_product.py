"""Live probe on a direct Tokopedia product PDP page."""
import json
import time
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from aps.scraper.core.normalizer import clean_currency_idr, parse_sold_count, normalize_unit
from aps.scraper.core.models import ScrapedProduct

FIXTURES_DIR = Path(r"D:\Arkin\SCRAPING\SCRAPING-APS\aps\scraper\fixtures\tokopedia")
FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
    "Sec-Ch-Ua": '"Not/A)Brand";v="8", "Chromium";v="126", "Google Chrome";v="126"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Upgrade-Insecure-Requests": "1",
}

def probe_pdp(pdp_url: str):
    print(f"[*] Probing Live Tokopedia PDP: {pdp_url}")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-http2",
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ]
        )
        context = browser.new_context(
            user_agent=USER_AGENT,
            viewport={"width": 1366, "height": 768},
            locale="id-ID",
            timezone_id="Asia/Jakarta",
            extra_http_headers=HEADERS,
        )
        page = context.new_page()
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.navigator.chrome = { runtime: {} };
        """)
        
        try:
            resp = page.goto(pdp_url, timeout=30000, wait_until="domcontentloaded")
            print(f"[*] Response Status: {resp.status if resp else 'N/A'}")
            
            # Wait 4 seconds for hydration
            page.wait_for_timeout(4000)
            
            html = page.content()
            
            # Save fixture file
            fixture_path = FIXTURES_DIR / "pdp_live_bimoli.html"
            fixture_path.write_text(html, encoding="utf-8")
            print(f"[+] Saved PDP fixture: {fixture_path} ({len(html):,} bytes)")
            
            soup = BeautifulSoup(html, "html.parser")
            
            # Check Title
            page_title = page.title()
            print(f"[*] Page Title: {page_title}")
            
            # 1. Product Name
            p_name_el = soup.find("h1", {"data-testid": "lblPDPDetailProductName"}) or soup.find("h1")
            p_name = p_name_el.get_text(strip=True) if p_name_el else page_title.split("|")[0].strip()
            
            # 2. Price
            p_price_el = soup.find(attrs={"data-testid": "lblPDPDetailProductPrice"})
            raw_price = p_price_el.get_text(strip=True) if p_price_el else None
            
            # Check if price is in JSON-LD
            schema_price = None
            schema_name = None
            schema_rating = None
            schema_reviews = None
            schema_images = []
            
            for s in soup.find_all("script", {"type": "application/ld+json"}):
                try:
                    data = json.loads(s.string)
                    if isinstance(data, dict) and data.get("@type") == "Product":
                        schema_name = data.get("name")
                        schema_images = data.get("image", [])
                        offers = data.get("offers", {})
                        if isinstance(offers, dict):
                            schema_price = offers.get("price")
                        elif isinstance(offers, list) and len(offers) > 0:
                            schema_price = offers[0].get("price")
                        agg_rating = data.get("aggregateRating", {})
                        if isinstance(agg_rating, dict):
                            schema_rating = agg_rating.get("ratingValue")
                            schema_reviews = agg_rating.get("reviewCount")
                except Exception:
                    pass
            
            # 3. Sold Count
            p_sold_el = soup.find(attrs={"data-testid": "lblPDPDetailProductSoldCounter"})
            raw_sold = p_sold_el.get_text(strip=True) if p_sold_el else None
            
            # 4. Rating
            p_rating_el = soup.find(attrs={"data-testid": "lblPDPDetailProductRatingNumber"})
            raw_rating = p_rating_el.get_text(strip=True) if p_rating_el else schema_rating
            
            # 5. Store info
            store_name_el = soup.find(attrs={"data-testid": "llbPDPFooterShopName"})
            store_name = store_name_el.get_text(strip=True) if store_name_el else None
            
            store_city_el = soup.find(attrs={"data-testid": "lblPDPFooterShopLocation"})
            store_city = store_city_el.get_text(strip=True) if store_city_el else None
            
            # Normalization
            clean_price = clean_currency_idr(raw_price) or (Decimal(schema_price) if schema_price else None)
            sold_count = parse_sold_count(raw_sold or "")
            qty, unit = normalize_unit(p_name)
            
            unit_price = (clean_price / qty) if (clean_price and qty > 0) else clean_price
            
            print("\n==========================================")
            print("  HASIL EKSTRAKSI 7 PILAR TOKOPEDIA PDP   ")
            print("==========================================")
            print(f"Product Name      : {p_name or schema_name}")
            print(f"Harga Bersih (IDR): Rp {clean_price:,.2f}" if clean_price else "Harga: N/A")
            print(f"Harga per Satuan  : Rp {unit_price:,.2f} / {unit}" if unit_price else "Unit Price: N/A")
            print(f"Jumlah Terjual    : {sold_count:,} unit ({raw_sold})")
            print(f"Rating            : {raw_rating} ★ (Ulasan: {schema_reviews})")
            print(f"Nama Toko         : {store_name}")
            print(f"Kota Toko         : {store_city}")
            print(f"Jumlah Foto Produk: {len(schema_images) if isinstance(schema_images, list) else 1}")
            print("==========================================\n")
            
            return {
                "name": p_name or schema_name,
                "price": clean_price,
                "unit_price": unit_price,
                "unit": unit,
                "sold": sold_count,
                "rating": raw_rating,
                "store": store_name,
                "city": store_city
            }
            
        except Exception as e:
            print(f"[!] Error during PDP probe: {e}")
            return None
        finally:
            browser.close()

if __name__ == "__main__":
    url = "https://www.tokopedia.com/toko-sembako-mikki/bimoli-2l-isi-1-pouch-2-pouch-minyak-goreng-premium-sembako-1734376061348513423"
    probe_pdp(url)
