"""Live probe for Tokopedia with HTTP/2 fix and stealth headers."""
import sys
import time
import json
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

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

def probe_tokopedia(target_url: str):
    print(f"[*] Navigating to: {target_url}", flush=True)
    
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--disable-http2",  # Bypass HTTP/2 protocol reset error
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-web-security",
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
        # Stealth overrides
        page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
            window.navigator.chrome = { runtime: {} };
            Object.defineProperty(navigator, 'languages', {get: () => ['id-ID', 'id', 'en-US', 'en']});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
        """)
        
        try:
            resp = page.goto(target_url, timeout=35000, wait_until="domcontentloaded")
            status = resp.status if resp else "unknown"
            print(f"[*] HTTP Status: {status}", flush=True)
            
            # Wait 4 seconds for JS rendering
            page.wait_for_timeout(4000)
            
            title = page.title()
            print(f"[*] Page Title: {title}", flush=True)
            
            html_content = page.content()
            
            # Save raw snapshot fixture
            fixture_file = FIXTURES_DIR / "probe_live_raw.html"
            fixture_file.write_text(html_content, encoding="utf-8")
            print(f"[+] Raw HTML saved to: {fixture_file} ({len(html_content)} bytes)", flush=True)
            
            # Analyze elements with BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")
            
            # Check for cards or product items
            cards = soup.select('[data-testid="master-product-card"]') or soup.select('[data-testid="divSRPProductWrapper"]') or soup.select('div.css-1asz3by') or soup.select('div.css-54k5sq')
            
            print(f"\n[+] Total Product Elements Found: {len(cards)}")
            
            extracted_items = []
            for i, card in enumerate(cards[:5]):
                # Try to extract title, price, store, rating
                title_el = card.find(attrs={"data-testid": "spnSRPProdName"}) or card.find("span", class_=lambda x: x and "css-20ggos" in x)
                title_text = title_el.get_text(strip=True) if title_el else None
                
                price_el = card.find(attrs={"data-testid": "spnSRPProdPrice"}) or card.find("div", class_=lambda x: x and "css-pp6c45" in x)
                price_text = price_el.get_text(strip=True) if price_el else None
                
                shop_el = card.find(attrs={"data-testid": "spnSRPProdShopLoc"}) or card.find(attrs={"data-testid": "spnSRPProdShopName"})
                shop_text = shop_el.get_text(strip=True) if shop_el else None
                
                rating_el = card.find(attrs={"data-testid": "spnSRPProdRatingNumber"})
                rating_text = rating_el.get_text(strip=True) if rating_el else None
                
                sold_el = card.find(attrs={"data-testid": "spnSRPProdSoldCounter"}) or card.find("span", class_=lambda x: x and "css-1whrsfl" in x)
                sold_text = sold_el.get_text(strip=True) if sold_el else None
                
                link_el = card.find("a", href=True)
                link_url = link_el["href"] if link_el else None
                
                extracted_items.append({
                    "title": title_text,
                    "price": price_text,
                    "shop": shop_text,
                    "rating": rating_text,
                    "sold": sold_text,
                    "link": link_url
                })
                print(f"  #{i+1}: {title_text} | {price_text} | {shop_text} | {sold_text} | {rating_text}")
                
            return extracted_items
            
        except Exception as e:
            print(f"[!] Error during probe: {e}", flush=True)
            return None
        finally:
            browser.close()

if __name__ == "__main__":
    test_url = "https://www.tokopedia.com/search?q=minyak%20goreng%20bimoli%202%20liter"
    if len(sys.argv) > 1:
        test_url = sys.argv[1]
    probe_tokopedia(test_url)
