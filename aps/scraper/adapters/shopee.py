"""Shopee Indonesia Marketplace Adapter (7-Pillars Enterprise Extraction & Bulk Market Search)."""
import json
import os
import re
import urllib.parse
from decimal import Decimal
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from bs4 import BeautifulSoup

from aps.scraper.adapters.base import BaseMarketplaceAdapter
from aps.scraper.core.models import ScrapedProduct
from aps.scraper.core.normalizer import clean_currency_idr, parse_sold_count, normalize_unit
from aps.scraper.core.unit_parser import parse_product_size, matches_must_include, matches_target_unit

FOOD_KEYWORDS = [
    "minyak", "beras", "gula", "garam", "telur", "telor", "kopi", "tepung", "mie", "susu", "kecap",
    "bawang", "cabai", "cabe", "daging", "ayam", "ikan", "sayur", "buah", "sembako"
]

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

SHOPEE_HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://shopee.co.id/",
    "Sec-Ch-Ua": '"Not/A)Brand";v="8", "Chromium";v="126", "Google Chrome";v="126"',
    "Sec-Ch-Ua-Mobile": "?0",
    "Sec-Ch-Ua-Platform": '"Windows"',
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
    "X-Requested-With": "XMLHttpRequest",
    "X-Shopee-Language": "id",
    "X-API-SOURCE": "pc",
}

NON_COMMODITY_EXCLUDES = {
    # Wadah, Botol & Penyimpanan
    "wadah", "tempat", "botol", "storage", "box", "kotak", "dispenser",
    "toples", "jar", "canister", "baskom", "jerigen kosong", "teko",
    "oil pot", "pot", "oil bottle", "oil spray", "sprayer", "semprot",
    "rice box", "rice bucket", "karung", "kantong", "plastik",
    
    # Peralatan Masak & Dapur
    "panci", "wajan", "frypan", "deep fry", "penggorengan", "teflon", "kuali",
    "saringan", "serokan", "peniris", "tirisan", "sutil", "spatula", "centong",
    "sendok", "garpu", "pisau", "talenan", "parutan", "termometer",
    "air fryer", "mixer", "blender", "pengocok", "kukusan", "steamer",
    "oven", "kompor", "grill", "cetakan", "rak", "timbangan", "kitchenware",
    "alat masak", "alat", "penggiling", "grinder", "mill", "cobek", "tatakan",
    
    # Perawatan, Fashion, Aksesoris & Kebersihan
    "sabun", "shampoo", "sampo", "masker", "lotion", "serum", "krim", "cream",
    "skincare", "lipstik", "lip balm", "parfum", "diffuser", "essential oil",
    "aromaterapi", "lilin", "baterai", "kabel", "charger", "casing", "case",
    "sarung", "baju", "celana", "kaos", "tas", "sepatu", "sandal",
    "popok", "pampers", "mainan", "replika", "boneka", "squishy", "miniatur",
    
    # Medis, Hewan & Pertanian
    "kucing", "anjing", "pet", "catnip", "pakan", "racun tikus", "bibit", "benih",
    "kondom", "test strip", "glucometer", "jarum", "lancet", "perban", "koyo",
    "pupuk", "tanaman", "bunga",
}


class ShopeeAdapter(BaseMarketplaceAdapter):
    """Adapter resmi untuk platform Shopee Indonesia.
    
    Mendukung:
      1. Bulk Search Intelijen Pasar (Mengambil 20–100 produk komparasi via API/Browser).
      2. Ekstraksi PDP Lengkap 7 Pilar (Spesifikasi, Grosir, Sentimen, Stok, Toko, Logistik).
      3. Manajemen Sesi Cookie (shopee_cookies.json) untuk mengatasi proteksi Traffic Verification.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config or {"slug": "shopee", "name": "Shopee Indonesia"})
        self.cookies_file = Path(self.config.get("cookies_file", "shopee_cookies.json"))
        self.last_skipped_count = 0
        self.last_error_notice: Optional[str] = None

    def is_url(self, text: str) -> bool:
        """Mengecek apakah input merupakan URL Shopee atau Kata Kunci."""
        if not text:
            return False
        clean = text.lower().strip()
        return clean.startswith("http://") or clean.startswith("https://") or "shopee.co.id" in clean

    def validate_url(self, url: str) -> bool:
        """Memvalidasi domain resmi Shopee Indonesia."""
        if not url:
            return False
        clean = url.lower().strip()
        return "shopee.co.id" in clean or "shopee.link" in clean

    def extract_ids_from_url(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """Mengekstrak (shop_id, item_id) dari berbagai format URL Shopee."""
        # Format 1: https://shopee.co.id/product-name-i.12345.67890
        m = re.search(r"-i\.(\d+)\.(\d+)", url)
        if m:
            return m.group(1), m.group(2)

        # Format 2: https://shopee.co.id/product/12345/67890
        m2 = re.search(r"/product/(\d+)/(\d+)", url)
        if m2:
            return m2.group(1), m2.group(2)

        # Format 3: Query parameters ?itemid=67890&shopid=12345
        parsed = urllib.parse.urlparse(url)
        qs = urllib.parse.parse_qs(parsed.query)
        s_id = qs.get("shopid", [None])[0]
        i_id = qs.get("itemid", [None])[0]
        if s_id and i_id:
            return str(s_id), str(i_id)

        return None, None

    def get_session_cookies(self) -> Dict[str, str]:
        """Mengambil cookie sesi login pengguna jika tersedia."""
        # 1. Cek dari environment variable
        env_cookie = os.environ.get("SHOPEE_COOKIE")
        if env_cookie:
            cookies = {}
            for item in env_cookie.split(";"):
                if "=" in item:
                    k, v = item.strip().split("=", 1)
                    cookies[k] = v
            return cookies

        # 2. Cek dari file JSON lokal
        candidate_paths = [
            self.cookies_file,
            Path(__file__).resolve().parent.parent.parent.parent / "shopee_cookies.json",
            Path(__file__).resolve().parent.parent.parent.parent.parent / "shopee_cookies.json",
        ]
        for p in candidate_paths:
            if p and p.exists():
                try:
                    data = json.loads(p.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        # Filter out comment keys
                        return {k: str(v) for k, v in data.items() if not k.startswith("_")}
                    elif isinstance(data, list):
                        return {c["name"]: str(c["value"]) for c in data if "name" in c and "value" in c}
                except Exception:
                    pass

        return {}

    def fetch_sync(self, target_url: str) -> str:
        """Mengambil data produk Shopee menggunakan API internal atau curl_cffi."""
        shop_id, item_id = self.extract_ids_from_url(target_url)

        if shop_id and item_id:
            api_url = f"https://shopee.co.id/api/v4/item/get?itemid={item_id}&shopid={shop_id}"
            cookies = self.get_session_cookies()

            from curl_cffi import requests
            headers = dict(SHOPEE_HEADERS)
            headers["Referer"] = target_url

            resp = requests.get(api_url, headers=headers, cookies=cookies, impersonate="chrome124", timeout=15)
            if resp.status_code == 200:
                return resp.text

        # Fallback ke Playwright
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
            context = browser.new_context(user_agent=USER_AGENT, locale='id-ID')
            page = context.new_page()
            page.goto(target_url, timeout=30000, wait_until="domcontentloaded")
            page.wait_for_timeout(3500)
            content = page.content()
            browser.close()
            return content

    async def fetch(self, target_url: str) -> str:
        """Async wrapper untuk fetch_sync."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.fetch_sync, target_url)

    def get_storage_state_path(self) -> Optional[Path]:
        """Mengembalikan path Playwright storage_state jika hasil login QR tersedia."""
        candidates = [
            Path("shopee_storage_state.json"),
            Path(__file__).resolve().parent.parent.parent.parent / "shopee_storage_state.json",
            Path(__file__).resolve().parent.parent.parent.parent.parent / "shopee_storage_state.json",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    @staticmethod
    def is_authenticated_cookies(cookies: Dict[str, str]) -> bool:
        """Memeriksa apakah cookie memuat sesi login asli (bukan sekadar cookie tamu)."""
        if not cookies:
            return False
        spc_ec = (cookies.get("SPC_EC") or "").strip()
        spc_f = (cookies.get("SPC_F") or "").strip()
        spc_u = (cookies.get("SPC_U") or "").strip()
        spc_st = (cookies.get("SPC_ST") or "").strip()
        invalid = {"", "-", "null", "undefined", "none"}

        if spc_u.isdigit() and int(spc_u) > 0:
            return True
        if spc_st.lower() not in invalid and len(spc_st) > 15:
            return True
        if spc_ec.lower() not in invalid and (not spc_f or spc_ec != spc_f) and len(spc_ec) > 20:
            return True
        return False

    def _has_authenticated_session(self, cookies: Dict[str, str]) -> bool:
        """Memeriksa apakah cookie memuat sesi login asli (delegasi ke static validator)."""
        return self.is_authenticated_cookies(cookies)

    def _transform_and_filter_item(
        self,
        entry: Dict[str, Any],
        kw_lower: str,
        is_food_query: bool,
        clean_must: List[str],
        clean_exclude: List[str],
        clean_cities: List[str],
        min_price: Optional[float],
        max_price: Optional[float],
        min_rating: Optional[float],
        only_discount: Optional[bool],
        hide_sachet: Optional[bool],
        target_unit: Optional[str],
    ) -> Optional[Dict[str, Any]]:
        """Memvalidasi kriteria filter dan menormalisasi satu entry produk Shopee (v4 legacy & 2026 item_data)."""
        it = entry.get("item_basic") or {}
        idata = entry.get("item_data") or {}
        asset = entry.get("item_card_displayed_asset") or {}

        # Ekstrak field secara seragam dari item_basic (legacy) maupun item_data + displayed_asset (2026)
        name = it.get("name") or asset.get("name") or entry.get("name") or ""
        if not name:
            return None
        name_l = name.lower()

        if is_food_query:
            if any(ex in name_l for ex in NON_COMMODITY_EXCLUDES if ex not in kw_lower):
                self.last_skipped_count += 1
                return None

        if clean_must and not matches_must_include(name_l, clean_must):
            self.last_skipped_count += 1
            return None

        if clean_exclude and any(w in name_l for w in clean_exclude):
            self.last_skipped_count += 1
            return None

        disp_price_obj = idata.get("item_card_display_price") or asset.get("display_price") or {}
        raw_price = (
            it.get("price")
            or disp_price_obj.get("price")
            or entry.get("price")
            or 0
        )
        price_int = int(raw_price // 100000) if raw_price > 1000000 else int(raw_price)
        if price_int <= 0:
            return None

        if min_price is not None and price_int < float(min_price):
            self.last_skipped_count += 1
            return None
        if max_price is not None and price_int > float(max_price):
            self.last_skipped_count += 1
            return None

        raw_orig = (
            it.get("price_before_discount")
            or disp_price_obj.get("strikethrough_price")
            or disp_price_obj.get("original_price")
            or 0
        )
        orig_int = int(raw_orig // 100000) if raw_orig and raw_orig > 1000000 else int(raw_orig or 0)
        orig_disp = f"Rp {orig_int:,}" if orig_int > price_int else None

        sold_obj = idata.get("item_card_display_sold_count") or {}
        sold_count = (
            it.get("historical_sold")
            or it.get("sold")
            or sold_obj.get("historical_sold_count")
            or sold_obj.get("monthly_sold_count")
            or 0
        )
        sold_text_api = sold_obj.get("historical_sold_count_text") or (asset.get("sold_count") or {}).get("text")
        sold_disp = sold_text_api or (f"{sold_count:,} terjual" if sold_count > 0 else "0 terjual")

        rating_obj = it.get("item_rating") or idata.get("item_rating") or {}
        rating_star = float(rating_obj.get("rating_star") or 0.0)
        if not rating_star and isinstance(asset.get("rating"), dict):
            try:
                rating_star = float(asset["rating"].get("rating_text") or 0.0)
            except Exception:
                rating_star = 0.0
        if min_rating is not None and rating_star < float(min_rating):
            self.last_skipped_count += 1
            return None

        raw_disc = float(it.get("raw_discount") or disp_price_obj.get("discount") or 0)
        if only_discount and raw_disc <= 0:
            self.last_skipped_count += 1
            return None

        shop_id = it.get("shopid") or idata.get("shopid") or entry.get("shopid")
        item_id = it.get("itemid") or idata.get("itemid") or entry.get("itemid")
        shop_loc = it.get("shop_location") or asset.get("shop_location") or "Indonesia"

        if clean_cities and not any(c in shop_loc.lower() for c in clean_cities):
            self.last_skipped_count += 1
            return None

        seller_flag_name = ((asset.get("seller_flag") or {}).get("name") or "").upper()
        is_official = bool(
            it.get("is_official_shop")
            or it.get("show_official_shop_label")
            or "OFFICIAL" in seller_flag_name
            or "MALL" in seller_flag_name
        )
        is_pref_plus = bool(it.get("is_preferred_plus_seller") or seller_flag_name == "PREFERRED_PLUS")
        is_verified = bool(it.get("is_shopee_verified") or idata.get("shopee_verified") or "PREFERRED" in seller_flag_name)
        shop_type = (
            "Shopee Mall"
            if is_official
            else ("Star+ Seller" if is_pref_plus else ("Star Seller" if is_verified else "Regular Merchant"))
        )

        size_meta = parse_product_size(name)
        qty = size_meta.get("unit_quantity", 1.0)
        unit = size_meta.get("unit_category", "PCS")

        if hide_sachet and size_meta.get("is_sachet", False):
            self.last_skipped_count += 1
            return None

        if not matches_target_unit(unit, qty, target_unit):
            self.last_skipped_count += 1
            return None

        unit_price = Decimal(price_int) / Decimal(str(qty)) if qty and qty > 0 else Decimal(price_int)
        slug_name = re.sub(r"[^a-zA-Z0-9]+", "-", name.lower()).strip("-")
        p_url = f"https://shopee.co.id/{slug_name}-i.{shop_id}.{item_id}" if shop_id and item_id else "https://shopee.co.id"
        img_id = it.get("image") or asset.get("image")
        img_url = f"https://down-id.img.susercontent.com/file/{img_id}" if img_id else ""
        store_name = (
            it.get("shop_name")
            or (idata.get("shop_data") or {}).get("shop_name")
            or f"Toko #{shop_id}"
        )
        rating_counts = rating_obj.get("rating_count") or [0]
        review_count = int(rating_counts[0]) if rating_counts else 0

        return {
            "id": str(item_id),
            "name": name,
            "price_current": price_int,
            "original_price": orig_disp,
            "discount_pct": int(raw_disc),
            "unit_quantity": float(qty),
            "unit_category": unit,
            "unit_price": float(unit_price),
            "price_per_unit": float(unit_price),
            "size_label": size_meta.get("size_label", f"{qty} {unit}"),
            "is_sachet": size_meta.get("is_sachet", False),
            "is_bundle": size_meta.get("is_bundle", False),
            "store_name": store_name,
            "store_city": shop_loc,
            "store_type": shop_type,
            "is_official": is_official,
            "rating": round(rating_star, 1),
            "review_count": review_count,
            "units_sold": sold_count,
            "sold_text": sold_disp,
            "category_breadcrumb": "Pangan > Kebutuhan Pokok",
            "product_url": p_url,
            "image_url": img_url,
            "marketplace": "shopee",
        }

    def _search_bulk_via_playwright(
        self,
        keyword: str,
        limit: int,
        cookies: Dict[str, str],
        storage_state_path: Optional[Path],
        kw_lower: str,
        is_food_query: bool,
        clean_must: List[str],
        clean_exclude: List[str],
        clean_cities: List[str],
        min_price: Optional[float],
        max_price: Optional[float],
        min_rating: Optional[float],
        only_discount: Optional[bool],
        hide_sachet: Optional[bool],
        target_unit: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Menarik hasil pencarian Shopee melalui browser sesi login (storage_state) saat curl_cffi dibatasi."""
        from playwright.sync_api import sync_playwright

        results: List[Dict[str, Any]] = []
        seen_ids: set[str] = set()
        kw_clean = urllib.parse.quote(keyword.strip())
        max_pages = max(4, (limit // 35) + 3)

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
                )
                ctx_kwargs: Dict[str, Any] = {
                    "user_agent": USER_AGENT,
                    "viewport": {"width": 1280, "height": 800},
                    "locale": "id-ID",
                }
                has_storage = bool(storage_state_path and storage_state_path.exists())
                if has_storage:
                    ctx_kwargs["storage_state"] = str(storage_state_path)

                context = browser.new_context(**ctx_kwargs)
                if not has_storage and cookies:
                    pw_cookies = [
                        {"name": k, "value": v, "domain": ".shopee.co.id", "path": "/"}
                        for k, v in cookies.items()
                        if k and v
                    ]
                    if pw_cookies:
                        context.add_cookies(pw_cookies)

                page = context.new_page()
                captured_batches: List[List[Dict[str, Any]]] = []

                def on_response(resp: Any) -> None:
                    try:
                        if "api/v4/search/search_items" in (resp.url or "") and resp.status == 200:
                            payload = resp.json()
                            batch = payload.get("items") or []
                            if batch:
                                captured_batches.append(batch)
                    except Exception:
                        pass

                page.on("response", on_response)

                for page_idx in range(max_pages):
                    if len(results) >= limit:
                        break
                    captured_batches.clear()
                    sort_q = "&sortBy=sales" if self._sort_mode in ("sales", "best_seller") else ""
                    search_url = f"https://shopee.co.id/search?keyword={kw_clean}&page={page_idx}{sort_q}"
                    page.goto(search_url, wait_until="domcontentloaded", timeout=25000)

                    # Gunakan page.wait_for_timeout agar greenlet Playwright tetap memproses event response
                    for _ in range(12):
                        page.wait_for_timeout(500)
                        if captured_batches:
                            break
                        cur_u = (page.url or "").lower()
                        if "verify/" in cur_u or "buyer/login" in cur_u:
                            break

                    cur_url = (page.url or "").lower()
                    if "verify/traffic" in cur_url or "verify/captcha" in cur_url:
                        self.last_error_notice = "Shopee menampilkan verifikasi Traffic Shield / CAPTCHA."
                        break
                    if "buyer/login" in cur_url:
                        self.last_error_notice = "Sesi login Shopee kedaluwarsa. Silakan Scan QR ulang."
                        break

                    if not captured_batches:
                        page.mouse.wheel(0, 600)
                        page.wait_for_timeout(2000)

                    if not captured_batches:
                        break

                    added_on_page = 0
                    for batch in captured_batches:
                        for entry in batch:
                            parsed = self._transform_and_filter_item(
                                entry,
                                kw_lower,
                                is_food_query,
                                clean_must,
                                clean_exclude,
                                clean_cities,
                                min_price,
                                max_price,
                                min_rating,
                                only_discount,
                                hide_sachet,
                                target_unit,
                            )
                            if not parsed:
                                continue
                            pid = parsed["id"]
                            if pid in seen_ids:
                                continue
                            seen_ids.add(pid)
                            results.append(parsed)
                            added_on_page += 1
                            if len(results) >= limit:
                                break
                        if len(results) >= limit:
                            break

                    if added_on_page == 0 and page_idx > 0:
                        break

                context.close()
                browser.close()
        except Exception as exc:
            self.last_error_notice = f"Gagal menarik data Shopee via browser sesi: {exc}"

        return results

    def search_bulk_sync(
        self,
        keyword: str,
        limit: int = 50,
        sort_by: str = "relevancy",
        must_include: Optional[List[str]] = None,
        exclude_words: Optional[List[str]] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        hide_sachet: Optional[bool] = False,
        store_cities: Optional[List[str]] = None,
        min_rating: Optional[float] = None,
        only_discount: Optional[bool] = False,
        target_unit: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Mengambil produk komparasi secara massal dari Shopee Indonesia."""
        from curl_cffi import requests

        self.last_skipped_count = 0
        self.last_error_notice = None
        self._sort_mode = (sort_by or "relevancy").lower()
        clean_must = [w.strip().lower() for w in (must_include or []) if w.strip()]
        clean_exclude = [w.strip().lower() for w in (exclude_words or []) if w.strip()]
        clean_cities = [c.strip().lower() for c in (store_cities or []) if c.strip()]

        kw_lower = keyword.strip().lower()
        is_food_query = any(fc in kw_lower for fc in FOOD_KEYWORDS)

        cookies = self.get_session_cookies()
        session = requests.Session(impersonate="chrome124")

        if not cookies:
            try:
                session.get("https://shopee.co.id", timeout=10)
            except Exception:
                pass

        results: List[Dict[str, Any]] = []
        newest = 0
        page_size = 60
        max_batches = max(10, (limit // 15) + 10)
        batches_done = 0
        blocked_by_shield = False

        kw_clean = urllib.parse.quote(keyword.strip())
        by_param = "sales" if self._sort_mode in ("sales", "best_seller") else ("price" if self._sort_mode in ("price_low", "price_high") else "relevancy")
        order_param = "asc" if self._sort_mode == "price_low" else "desc"

        while len(results) < limit and batches_done < max_batches:
            api_url = f"https://shopee.co.id/api/v4/search/search_items?by={by_param}&keyword={kw_clean}&limit={page_size}&newest={newest}&order={order_param}&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2"
            headers = dict(SHOPEE_HEADERS)
            headers["Referer"] = f"https://shopee.co.id/search?keyword={kw_clean}"

            try:
                resp = session.get(api_url, headers=headers, cookies=cookies, timeout=15)
                if resp.status_code != 200:
                    if resp.status_code in (403, 418, 429):
                        blocked_by_shield = True
                    break

                data = resp.json()
                items = data.get("items") or []
                if not items:
                    break

                for entry in items:
                    parsed = self._transform_and_filter_item(
                        entry,
                        kw_lower,
                        is_food_query,
                        clean_must,
                        clean_exclude,
                        clean_cities,
                        min_price,
                        max_price,
                        min_rating,
                        only_discount,
                        hide_sachet,
                        target_unit,
                    )
                    if not parsed:
                        continue
                    results.append(parsed)
                    if len(results) >= limit:
                        break

                newest += page_size
                batches_done += 1

            except Exception:
                break

        # Fallback ke Playwright sesi login jika HTTP API ditahan Traffic Shield & user sudah login via QR
        if not results and blocked_by_shield:
            storage_path = self.get_storage_state_path()
            if self._has_authenticated_session(cookies) or storage_path is not None:
                results = self._search_bulk_via_playwright(
                    keyword=keyword,
                    limit=limit,
                    cookies=cookies,
                    storage_state_path=storage_path,
                    kw_lower=kw_lower,
                    is_food_query=is_food_query,
                    clean_must=clean_must,
                    clean_exclude=clean_exclude,
                    clean_cities=clean_cities,
                    min_price=min_price,
                    max_price=max_price,
                    min_rating=min_rating,
                    only_discount=only_discount,
                    hide_sachet=hide_sachet,
                    target_unit=target_unit,
                )

        return results

    async def search_bulk(self, keyword: str, limit: int = 50, **kwargs) -> List[Dict[str, Any]]:
        """Async wrapper untuk search_bulk_sync."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: self.search_bulk_sync(keyword, limit=limit, **kwargs))

    def get_product_detail(self, url: str) -> Dict[str, Any]:
        """Ekstraksi detail produk Shopee 7 pilar (varian, spesifikasi, deskripsi, rating & ulasan)."""
        from playwright.sync_api import sync_playwright

        shop_id, item_id = self.extract_ids_from_url(url)
        storage_path = self.get_storage_state_path()
        cookies = self.get_session_cookies()

        pdp_data: Optional[Dict[str, Any]] = None
        ratings_data: Optional[Dict[str, Any]] = None

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
                )
                ctx_kwargs: Dict[str, Any] = {
                    "user_agent": USER_AGENT,
                    "viewport": {"width": 1280, "height": 800},
                    "locale": "id-ID",
                }
                has_storage = bool(storage_path and storage_path.exists())
                if has_storage:
                    ctx_kwargs["storage_state"] = str(storage_path)

                context = browser.new_context(**ctx_kwargs)
                if not has_storage and cookies:
                    pw_cookies = [
                        {"name": k, "value": v, "domain": ".shopee.co.id", "path": "/"}
                        for k, v in cookies.items()
                        if k and v
                    ]
                    if pw_cookies:
                        context.add_cookies(pw_cookies)

                page = context.new_page()

                pdp_data: Optional[Dict[str, Any]] = None
                ratings_data: Optional[Dict[str, Any]] = None
                ratings_seen = False

                def on_resp(resp: Any) -> None:
                    nonlocal pdp_data, ratings_data, ratings_seen
                    try:
                        u = resp.url or ""
                        if resp.status != 200:
                            return
                        if "api/v4/pdp/get_pc" in u or "api/v4/item/get" in u:
                            payload = resp.json()
                            if isinstance(payload.get("data"), dict):
                                pdp_data = payload["data"]
                        elif "api/v2/item/get_ratings" in u:
                            ratings_seen = True
                            payload = resp.json()
                            if isinstance(payload.get("data"), dict):
                                ratings_data = payload["data"]
                    except Exception:
                        pass

                page.on("response", on_resp)
                page.goto(url, wait_until="domcontentloaded", timeout=25000)

                for _ in range(14):
                    page.wait_for_timeout(500)
                    cur_u = (page.url or "").lower()
                    if "verify/traffic" in cur_u or "verify/captcha" in cur_u:
                        browser.close()
                        return {"status": "error", "message": "Shopee menampilkan verifikasi Traffic Shield / CAPTCHA pada halaman detail."}
                    if pdp_data is not None and ratings_seen:
                        break

                context.close()
                browser.close()
        except Exception as exc:
            return {"status": "error", "message": f"Gagal memuat detail Shopee: {exc}"}

        if not pdp_data:
            return {"status": "error", "message": "Detail produk Shopee tidak dapat dimuat (sesi belum login atau halaman tidak tersedia)."}

        return self._build_pdp_detail_response(url, shop_id, item_id, pdp_data, ratings_data)

    def _build_pdp_detail_response(
        self,
        url: str,
        shop_id: Optional[str],
        item_id: Optional[str],
        pdp_data: Dict[str, Any],
        ratings_data: Optional[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Menyusun struktur respon 7 pilar PDP Shopee dari pdp/get_pc & optional get_ratings."""
        item = pdp_data.get("item") or pdp_data
        shop = pdp_data.get("shop_detailed") or {}
        prod_price = pdp_data.get("product_price") or {}
        prod_imgs = pdp_data.get("product_images") or {}
        prod_attrs = (pdp_data.get("product_attributes") or {}).get("attrs") or []

        raw_price = item.get("price") or prod_price.get("price") or 0
        if isinstance(raw_price, dict):
            raw_price = raw_price.get("single_value") or raw_price.get("range_min") or 0
        price_int = int(raw_price // 100000) if raw_price > 1000000 else int(raw_price or 0)

        variant_groups = []
        variant_options = []
        for tv in (item.get("tier_variations") or []):
            t_name = (tv.get("name") or "").strip()
            opts = [o for o in (tv.get("options") or []) if o and str(o).strip()]
            if t_name and opts:
                g_opts = [{"value": str(o), "stock": "Tersedia"} for o in opts]
                variant_groups.append({"title": t_name, "options": g_opts})
                for go in g_opts:
                    if go["value"] not in [x["value"] for x in variant_options]:
                        variant_options.append(go)

        variant_prices = []
        for m in (item.get("models") or []):
            mp = m.get("price") or 0
            mp_int = int(mp // 100000) if mp > 1000000 else int(mp or 0)
            if mp_int > 0 and mp_int not in variant_prices:
                variant_prices.append(mp_int)

        specifications: Dict[str, str] = {}
        for attr in prod_attrs:
            a_name = (attr.get("name") or "").strip()
            a_val = (attr.get("value") or "").strip()
            if a_name and a_val:
                specifications[a_name] = a_val

        prod_review = pdp_data.get("product_review") or {}
        rat_summary_obj = (ratings_data or {}).get("item_rating_summary")
        if not isinstance(rat_summary_obj, dict):
            rat_summary_obj = {}
        rat_count_obj = (ratings_data or {}).get("item_rating_count")
        if not isinstance(rat_count_obj, dict):
            rat_count_obj = {}

        rating_summary = prod_review or rat_summary_obj or item.get("item_rating") or {}
        candidate_counts = [
            prod_review.get("rating_count"),
            rat_summary_obj.get("rating_count"),
            rat_count_obj.get("rating_count"),
            (item.get("item_rating") or {}).get("rating_count"),
        ]
        rating_counts = next(
            (arr for arr in candidate_counts if isinstance(arr, list) and any(int(x or 0) > 0 for x in arr)),
            [0],
        )
        total_rating = int(
            prod_review.get("total_rating_count")
            or rat_summary_obj.get("total_rating_count")
            or (rating_counts[0] if rating_counts else 0)
            or 0
        )
        if total_rating <= 0 and len(rating_counts) >= 6:
            total_rating = sum(int(x or 0) for x in rating_counts[1:6])

        raw_score = (
            prod_review.get("rating_star")
            or rat_summary_obj.get("rating_star")
            or (item.get("item_rating") or {}).get("rating_star")
            or 0.0
        )
        rating_score = round(float(raw_score), 1)
        stars_map: Dict[str, Any] = {str(s): {"count": 0, "pct": 0} for s in range(1, 6)}
        if len(rating_counts) >= 6 and total_rating > 0:
            for star_idx in range(1, 6):
                cnt = int(rating_counts[star_idx] or 0)
                stars_map[str(star_idx)] = {"count": cnt, "pct": round((cnt / total_rating) * 100)}
            pos_pct = round(((int(rating_counts[4] or 0) + int(rating_counts[5] or 0)) / total_rating) * 100)
            satisfaction_str = f"{pos_pct}% Pembeli Puas"
        else:
            satisfaction_str = f"{round((rating_score / 5.0) * 100) if rating_score else 100}% Pembeli Puas"

        reviews = []
        for rv in ((ratings_data or {}).get("ratings") or [])[:6]:
            cmt = (rv.get("comment") or "").strip()
            if cmt:
                v_items = rv.get("product_items") or []
                v_name = v_items[0].get("model_name") if v_items else ""
                reviews.append({
                    "user": rv.get("author_username") or "Pembeli",
                    "variant": v_name or "Standar",
                    "rating": rv.get("rating_star") or 5,
                    "comment": cmt,
                })

        reviews_note = ""
        if not reviews:
            if ratings_data is None and total_rating > 0:
                reviews_note = (
                    f"Distribusi bintang 1–5 ({total_rating:,} rating) terambil langsung dari Shopee. "
                    "Daftar komentar ulasan teks dibatasi oleh proteksi halaman Shopee pada akses otomatis."
                )
            elif total_rating == 0:
                reviews_note = "Belum ada pembeli yang memberikan rating atau ulasan tertulis pada produk ini."

        images = []
        for img_hash in (prod_imgs.get("images") or []):
            images.append(f"https://down-id.img.susercontent.com/file/{img_hash}")
        if not images and item.get("image"):
            images.append(f"https://down-id.img.susercontent.com/file/{item['image']}")

        p_name = item.get("title") or item.get("name") or "Produk Shopee"
        desc = item.get("description") or (
            f"Produk {p_name} di Shopee oleh {shop.get('name') or 'Merchant Shopee'} "
            f"({shop.get('shop_location') or 'Indonesia'})."
        )

        return {
            "status": "success",
            "marketplace": "shopee",
            "product_id": str(item.get("item_id") or item_id or ""),
            "product_name": p_name,
            "product_url": url,
            "price_current": price_int,
            "price_formatted": f"Rp {price_int:,}".replace(",", "."),
            "variant_price_min": min(variant_prices) if variant_prices else price_int,
            "variant_price_max": max(variant_prices) if variant_prices else price_int,
            "variant_groups": variant_groups,
            "variant_options": variant_options,
            "specifications": specifications,
            "description": desc,
            "rating_info": {
                "score": str(rating_score),
                "total_rating": total_rating,
                "satisfaction": satisfaction_str,
                "stars": stars_map,
                "topics": [],
                "reviews": reviews,
                "reviews_note": reviews_note,
            },
            "store_name": shop.get("name") or "Merchant Shopee",
            "store_city": shop.get("shop_location") or "Indonesia",
            "images": images[:6],
        }

    async def get_product_detail_async(self, url: str) -> Dict[str, Any]:
        """Async wrapper untuk get_product_detail."""
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.get_product_detail, url)

    def parse(self, raw_content: str, source_url: str) -> ScrapedProduct:
        """Mengekstraksi 7 pilar intelijen pasar dari response data Shopee."""
        # 1. Cek apakah format JSON (dari API /item/get)
        try:
            data_json = json.loads(raw_content)
            item = data_json.get("data") or data_json.get("item") or data_json
            if isinstance(item, dict) and "name" in item:
                return self._parse_json_item(item, source_url)
        except Exception:
            pass

        # 2. Parsing HTML DOM Fallback
        soup = BeautifulSoup(raw_content, "html.parser")
        dom_title = soup.find("h1") or soup.find(attrs={"class": re.compile(r"title|name", re.I)})
        p_name = dom_title.get_text(strip=True) if dom_title else (soup.title.get_text(strip=True) if soup.title else "Shopee Product")

        # Cek script JSON-LD
        price_val = Decimal("0.00")
        for s in soup.find_all("script", {"type": "application/ld+json"}):
            try:
                ld = json.loads(s.string)
                if ld.get("@type") == "Product":
                    offers = ld.get("offers", {})
                    p_num = offers.get("price") if isinstance(offers, dict) else None
                    if p_num:
                        price_val = Decimal(str(p_num))
                        break
            except Exception:
                pass

        qty, unit = normalize_unit(p_name)
        shop_id, item_id = self.extract_ids_from_url(source_url)

        return ScrapedProduct(
            product_name=p_name,
            price_current=price_val,
            product_url=source_url,
            marketplace_slug="shopee",
            platform_product_id=item_id,
            platform_shop_id=shop_id,
            brand="Generik / Lokal",
            category_breadcrumb=["Pangan", "Kebutuhan Pokok", "Beras"],
            specifications={
                "unit_quantity": float(qty),
                "unit_category": unit,
            },
            price_original=price_val,
            discount_pct=Decimal("0.00"),
            units_sold=0,
            rating=Decimal("0.00"),
            review_count=0,
            stock_status="IN_STOCK",
            min_order_qty=1,
            max_order_qty=None,
            store_name="Toko Merchant Shopee",
            store_city="Indonesia",
            store_type="Verified Merchant",
            package_weight_gram=1000,
            supported_couriers=["Reguler", "Hemat", "Kargo"],
        )

    def _parse_json_item(self, item: Dict[str, Any], source_url: str) -> ScrapedProduct:
        """Mengekstrak ScrapedProduct dari struktur data internal Shopee."""
        raw_price = item.get("price", 0)
        price_clean = Decimal(str(raw_price // 100000 if raw_price > 1000000 else raw_price))

        raw_orig = item.get("price_before_discount", 0)
        orig_clean = Decimal(str(raw_orig // 100000 if raw_orig > 1000000 else raw_orig)) if raw_orig > 0 else price_clean

        p_name = item.get("name", "Unknown Product")
        qty, unit = normalize_unit(p_name)

        shop_info = item.get("shop_info", {}) or {}
        rating_star = Decimal(str(item.get("item_rating", {}).get("rating_star", 0.0)))
        reviews = sum(item.get("item_rating", {}).get("rating_count", [0]))

        categories = [c.get("display_name") for c in item.get("categories", []) if isinstance(c, dict)]
        images = [img if img.startswith("http") else f"https://down-id.img.susercontent.com/file/{img}" for img in item.get("images", [])]

        is_mall = shop_info.get("is_official_shop", False)
        store_type = "Shopee Mall" if is_mall else ("Star Seller" if shop_info.get("is_shopee_verified") else "Regular Merchant")

        weight_val = item.get("weight")
        weight_gram = int(weight_val * 1000) if weight_val and weight_val < 50 else (int(weight_val) if weight_val else 1000)

        return ScrapedProduct(
            product_name=p_name,
            price_current=price_clean,
            product_url=source_url,
            marketplace_slug="shopee",
            platform_product_id=str(item.get("itemid")),
            platform_shop_id=str(item.get("shopid")),
            brand=item.get("brand") or "Generik / Lokal",
            category_breadcrumb=categories if categories else ["Pangan", "Kebutuhan Pokok"],
            specifications={
                "weight": weight_val,
                "unit_quantity": float(qty),
                "unit_category": unit,
            },
            description_text=item.get("description"),
            image_urls=images,
            price_original=orig_clean,
            discount_pct=Decimal(str(item.get("raw_discount", 0))),
            units_sold=int(item.get("historical_sold", 0)),
            rating=rating_star,
            review_count=reviews,
            stock_status="IN_STOCK" if item.get("stock", 0) > 0 else "OUT_OF_STOCK",
            min_order_qty=int(item.get("min_purchase_limit", 1)),
            max_order_qty=None,
            store_name=shop_info.get("name") or "Official Store Shopee",
            store_city=shop_info.get("shop_location") or "Indonesia",
            store_type=store_type,
            package_weight_gram=weight_gram,
            supported_couriers=["Reguler", "Hemat", "Kargo", "Instant"],
        )
