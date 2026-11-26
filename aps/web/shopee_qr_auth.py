"""Shopee QR In-App Login Session Manager & Desktop Browser Helper.

Provides:
  1. In-app headless QR code capture + live session polling so users can link
     their own Shopee account directly inside the web dashboard modal without
     opening DevTools or separate windows.
  2. Clean desktop browser login helper without persistent-profile Lockfile
     collisions, plus Windows desktop-isolation detection (`exebox-*`).
"""
from __future__ import annotations

import base64
import ctypes
import json
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent.parent.parent
COOKIES_FILE = BASE_DIR / "shopee_cookies.json"
STORAGE_STATE_FILE = BASE_DIR / "shopee_storage_state.json"

SHOPEE_LOGIN_QR_URL = "https://shopee.co.id/buyer/login/qr"
CHROME_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)


def get_windows_desktop_name() -> str:
    """Return current Windows thread desktop name (e.g. 'Default' or 'exebox-...')."""
    if sys.platform != "win32":
        return ""
    try:
        u32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        h_desk = u32.GetThreadDesktop(k32.GetCurrentThreadId())
        if not h_desk:
            return ""
        buf = ctypes.create_unicode_buffer(256)
        needed = ctypes.c_ulong()
        # UOI_NAME = 2
        if u32.GetUserObjectInformationW(h_desk, 2, buf, ctypes.sizeof(buf), ctypes.byref(needed)):
            return buf.value or ""
    except Exception:
        pass
    return ""


def is_isolated_desktop() -> bool:
    """Return True when running inside a non-visible sandbox desktop (exebox-*)."""
    desk = get_windows_desktop_name().lower()
    return desk.startswith("exebox")


from aps.scraper.adapters.shopee import ShopeeAdapter


def is_shopee_cookie_logged_in(cookies: Dict[str, str]) -> bool:
    """Check whether cookies contain a genuine authenticated Shopee session."""
    return ShopeeAdapter.is_authenticated_cookies(cookies)


def _merge_cookies_safely(all_cookies: list[Dict[str, Any]]) -> Dict[str, str]:
    """Merge Playwright cookie list without letting placeholder '-' overwrite real tokens."""
    merged: Dict[str, str] = {}
    for c in all_cookies:
        name = (c.get("name") or "").strip()
        val = str(c.get("value") or "")
        if not name:
            continue
        prev = merged.get(name, "")
        if not prev or prev == "-":
            merged[name] = val
        elif val and val != "-" and len(val) > len(prev):
            merged[name] = val
    return merged


def _check_authenticated_in_context(page: Any, context: Any) -> tuple[bool, Dict[str, str], str]:
    """Check both cookies and Shopee post-login page/account API cleanly."""
    cookie_dict = _merge_cookies_safely(context.cookies())
    cur_url = (page.url or "").lower()

    # Do not check Shopee login status if we hit a verification shield
    if "verify/captcha" in cur_url or "verify/traffic" in cur_url:
        return False, cookie_dict, ""

    # If redirected off /buyer/login to shopee.co.id home/landing, wait briefly for post-login cookies
    left_login_page = (
        "shopee.co.id" in cur_url
        and "/buyer/login" not in cur_url
        and "verify/" not in cur_url
    )
    if left_login_page:
        try:
            time.sleep(1.5)
            cookie_dict = _merge_cookies_safely(context.cookies())
        except Exception:
            pass
        # Query account basic info inside browser session to confirm userid & flush cookies
        try:
            acct = page.evaluate(
                """async () => {
                    try {
                        const r = await fetch('/api/v4/account/basic/get_account_info', {credentials: 'include'});
                        return await r.json();
                    } catch (e) {
                        return null;
                    }
                }"""
            )
            if isinstance(acct, dict):
                uid = (acct.get("data") or {}).get("userid")
                if uid and str(uid).isdigit() and int(uid) > 0:
                    cookie_dict = _merge_cookies_safely(context.cookies())
                    if not cookie_dict.get("SPC_U") or cookie_dict.get("SPC_U") == "-":
                        cookie_dict["SPC_U"] = str(uid)
                    return True, cookie_dict, str(uid)
        except Exception:
            pass
        if is_shopee_cookie_logged_in(cookie_dict):
            return True, cookie_dict, cookie_dict.get("SPC_U", "")

    if is_shopee_cookie_logged_in(cookie_dict):
        return True, cookie_dict, cookie_dict.get("SPC_U", "")

    return False, cookie_dict, ""


def _save_authenticated_session(context: Any, cookie_dict: Dict[str, str]) -> None:
    """Persist Shopee cookies and Playwright storage state atomically."""
    COOKIES_FILE.write_text(json.dumps(cookie_dict, indent=2), encoding="utf-8")
    try:
        context.storage_state(path=str(STORAGE_STATE_FILE))
    except Exception:
        pass


def _prepare_qr_page(page: Any) -> None:
    """Dismiss initial Shopee language picker and enable 'Tetap Login' if visible."""
    try:
        btn = page.locator("button", has_text="Bahasa Indonesia")
        if btn.count() > 0 and btn.first.is_visible():
            btn.first.click(timeout=3000)
            time.sleep(1.2)
    except Exception:
        pass

    try:
        lbl = page.locator("text=Tetap Login").first
        if lbl.count() > 0 and lbl.is_visible():
            # Only click if underlying checkbox is not already checked
            is_checked = page.evaluate(
                """() => {
                    const el = document.querySelector('input[type="checkbox"]');
                    return el ? !!el.checked : false;
                }"""
            )
            if not is_checked:
                lbl.click(timeout=2000)
    except Exception:
        pass


def _capture_qr_card_b64(page: Any) -> Optional[str]:
    """Screenshot the clean Shopee QR/verification card and return data URI."""
    try:
        box = page.evaluate(
            """() => {
                const keywords = [
                    "Scan kode QR",
                    "Log in dengan QR",
                    "Konfirmasi",
                    "Verifikasi",
                    "kedaluwarsa",
                    "kadaluarsa",
                    "Muat ulang"
                ];
                const candidates = Array.from(document.querySelectorAll("div, form")).filter(el => {
                    const t = (el.innerText || "");
                    const r = el.getBoundingClientRect();
                    return keywords.some(k => t.includes(k))
                        && r.width >= 280 && r.width <= 520
                        && r.height >= 260 && r.height <= 680;
                });
                if (!candidates.length) return null;
                candidates.sort((a, b) => {
                    const ra = a.getBoundingClientRect();
                    const rb = b.getBoundingClientRect();
                    return (ra.width * ra.height) - (rb.width * rb.height);
                });
                const r = candidates[0].getBoundingClientRect();
                return {
                    x: Math.max(0, r.x),
                    y: Math.max(0, r.y),
                    width: r.width,
                    height: r.height
                };
            }"""
        )
        if box and box["width"] > 0 and box["height"] > 0:
            raw_bytes = page.screenshot(type="png", clip=box)
        else:
            raw_bytes = page.screenshot(type="png", clip={"x": 700, "y": 90, "width": 520, "height": 600})
        return "data:image/png;base64," + base64.b64encode(raw_bytes).decode("ascii")
    except Exception:
        return None


class ShopeeQRLoginManager:
    """Thread-safe single-active-session manager for headless in-modal Shopee QR login."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._active: Optional[Dict[str, Any]] = None

    def _public_snapshot(self, state: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "session_id": state["session_id"],
            "status": state["status"],
            "qr_image": state["qr_image"],
            "message": state["message"],
            "user_id": state["user_id"],
            "cookie_count": state["cookie_count"],
        }

    def start_session(self) -> Dict[str, Any]:
        """Cancel any previous QR session and start a new headless Playwright QR worker."""
        prev_stop: Optional[threading.Event] = None
        state: Dict[str, Any] = {
            "session_id": uuid.uuid4().hex[:12],
            "status": "initializing",
            "qr_image": None,
            "message": "Menyiapkan QR Code resmi dari Shopee...",
            "user_id": "",
            "cookie_count": 0,
            "stop_event": threading.Event(),
            "refresh_event": threading.Event(),
            "ready_event": threading.Event(),
            "updated_at": time.time(),
        }
        with self._lock:
            if self._active is not None:
                prev_stop = self._active.get("stop_event")
            self._active = state

        if prev_stop is not None:
            prev_stop.set()
            time.sleep(0.3)

        worker = threading.Thread(target=self._worker_loop, args=(state,), daemon=True)
        worker.start()

        # Wait briefly until initial QR image is captured (or error occurs)
        state["ready_event"].wait(timeout=15.0)
        with self._lock:
            return self._public_snapshot(state)

    def get_status(self, session_id: str) -> Dict[str, Any]:
        """Return latest live status and QR image for the given session_id."""
        with self._lock:
            if not self._active or self._active["session_id"] != session_id:
                return {
                    "session_id": session_id,
                    "status": "cancelled",
                    "qr_image": None,
                    "message": "Sesi QR sudah ditutup atau digantikan sesi baru.",
                    "user_id": "",
                    "cookie_count": 0,
                }
            return self._public_snapshot(self._active)

    def refresh_session(self, session_id: str) -> Dict[str, Any]:
        """Signal the active QR session to reload a fresh QR code."""
        with self._lock:
            if not self._active or self._active["session_id"] != session_id:
                return {"session_id": session_id, "status": "cancelled", "message": "Sesi tidak ditemukan."}
            self._active["refresh_event"].set()
            self._active["message"] = "Memuat ulang kode QR Shopee..."
            return self._public_snapshot(self._active)

    def cancel_session(self, session_id: Optional[str] = None) -> None:
        """Stop an active QR login session cleanly."""
        with self._lock:
            if not self._active:
                return
            if session_id and self._active["session_id"] != session_id:
                return
            self._active["stop_event"].set()
            if self._active["status"] in ("initializing", "waiting_scan", "scanned_confirm", "expired"):
                self._active["status"] = "cancelled"

    def _worker_loop(self, state: Dict[str, Any]) -> None:
        from playwright.sync_api import sync_playwright

        stop_event: threading.Event = state["stop_event"]
        refresh_event: threading.Event = state["refresh_event"]
        ready_event: threading.Event = state["ready_event"]

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
                )
                context = browser.new_context(
                    user_agent=CHROME_USER_AGENT,
                    viewport={"width": 1280, "height": 800},
                    locale="id-ID",
                )
                context.add_cookies(
                    [{"name": "language", "value": "id", "domain": ".shopee.co.id", "path": "/"}]
                )
                page = context.new_page()
                page.goto(SHOPEE_LOGIN_QR_URL, wait_until="domcontentloaded", timeout=20000)
                time.sleep(2.2)
                _prepare_qr_page(page)

                img_b64 = _capture_qr_card_b64(page)
                with self._lock:
                    state["qr_image"] = img_b64
                    state["status"] = "waiting_scan" if img_b64 else "error"
                    state["message"] = (
                        "Scan QR ini via aplikasi Shopee di HP Anda (ikon Scan di pojok kanan atas kolom pencarian)."
                        if img_b64
                        else "Gagal memuat gambar QR Code Shopee."
                    )
                    state["updated_at"] = time.time()
                ready_event.set()

                if not img_b64:
                    browser.close()
                    return

                deadline = time.time() + 180.0
                while time.time() < deadline and not stop_event.is_set():
                    try:
                        current_url = (page.url or "").lower()
                        if "verify/captcha" in current_url or "verify/traffic" in current_url:
                            with self._lock:
                                state["status"] = "blocked_captcha"
                                state["message"] = (
                                    "Shopee menampilkan verifikasi keamanan/CAPTCHA tambahan pada sesi headless. "
                                    "Silakan gunakan skrip LOGIN_SHOPEE.bat di folder proyek untuk login lewat browser desktop."
                                )
                            break

                        logged_in, cookie_dict, uid = _check_authenticated_in_context(page, context)
                        if logged_in:
                            _save_authenticated_session(context, cookie_dict)
                            print(
                                f"[ShopeeQR] Authenticated! url={page.url} uid={uid} cookie_keys={sorted(cookie_dict.keys())}",
                                flush=True,
                            )
                            with self._lock:
                                state["status"] = "success"
                                state["user_id"] = uid
                                state["cookie_count"] = len(cookie_dict)
                                state["message"] = (
                                    f"Berhasil! Akun Shopee terhubung ({len(cookie_dict)} cookie sesi tersimpan)."
                                )
                            break

                        if refresh_event.is_set():
                            refresh_event.clear()
                            page.goto(SHOPEE_LOGIN_QR_URL, wait_until="domcontentloaded", timeout=20000)
                            time.sleep(2.0)
                            _prepare_qr_page(page)

                        if "/buyer/login" not in current_url:
                            with self._lock:
                                state["status"] = "scanned_confirm"
                                state["message"] = "Login terdeteksi! Menyimpan sesi akun Shopee Anda..."
                            time.sleep(1.0)
                            continue

                        live_img = _capture_qr_card_b64(page)
                        body_text = ""
                        try:
                            body_text = (page.locator("body").inner_text(timeout=1500) or "").lower()
                        except Exception:
                            pass

                        with self._lock:
                            if live_img:
                                state["qr_image"] = live_img
                            if "kedaluwarsa" in body_text or "kadaluarsa" in body_text or "muat ulang" in body_text:
                                state["status"] = "expired"
                                state["message"] = "Kode QR sudah kedaluwarsa. Klik 'Muat Ulang QR' untuk mendapatkan QR baru."
                            elif "konfirmasi" in body_text or "pindai" in body_text or "berhasil" in body_text:
                                state["status"] = "scanned_confirm"
                                state["message"] = "QR berhasil dipindai! Ketuk 'Konfirmasi Login' di aplikasi Shopee HP Anda..."
                            else:
                                state["status"] = "waiting_scan"
                                state["message"] = (
                                    "Scan QR ini via aplikasi Shopee di HP Anda (ikon Scan di pojok kanan atas kolom cari)."
                                )
                            state["updated_at"] = time.time()
                    except Exception:
                        pass

                    time.sleep(1.2)

                with self._lock:
                    if state["status"] in ("waiting_scan", "scanned_confirm", "expired") and not stop_event.is_set():
                        state["status"] = "expired"
                        state["message"] = "Batas waktu 3 menit habis. Klik 'Muat Ulang QR' untuk mencoba lagi."

                try:
                    context.close()
                    browser.close()
                except Exception:
                    pass
        except Exception as exc:
            with self._lock:
                state["status"] = "error"
                state["message"] = f"Gagal menjalankan sesi QR Shopee: {exc}"
            ready_event.set()


qr_login_manager = ShopeeQRLoginManager()


def run_desktop_browser_login(timeout_sec: int = 120) -> Dict[str, Any]:
    """Launch visible Chromium on the user's real desktop (without locked profile dirs)."""
    if is_isolated_desktop():
        desk = get_windows_desktop_name()
        return {
            "success": False,
            "reason": "isolated_desktop",
            "message": (
                f"Server berjalan di sesi latar belakang terisolasi ({desk}) sehingga jendela popup "
                "tidak bisa tampil di layar Anda. Gunakan tombol 'Tampilkan QR Code Shopee' di atas "
                "(tanpa buka browser baru), atau klik 2x file LOGIN_SHOPEE.bat di folder SCRAPING-APS."
            ),
        }

    from playwright.sync_api import sync_playwright

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=False,
                args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
            )
            context = browser.new_context(
                user_agent=CHROME_USER_AGENT,
                viewport={"width": 520, "height": 680},
                locale="id-ID",
            )
            context.add_cookies(
                [{"name": "language", "value": "id", "domain": ".shopee.co.id", "path": "/"}]
            )
            page = context.new_page()
            page.goto(SHOPEE_LOGIN_QR_URL, wait_until="domcontentloaded", timeout=25000)
            time.sleep(1.5)
            _prepare_qr_page(page)

            start_time = time.time()
            while time.time() - start_time < timeout_sec:
                try:
                    logged_in, cookie_dict, uid = _check_authenticated_in_context(page, context)
                    if logged_in:
                        _save_authenticated_session(context, cookie_dict)
                        try:
                            context.close()
                            browser.close()
                        except Exception:
                            pass
                        return {
                            "success": True,
                            "cookie_count": len(cookie_dict),
                            "user_id": uid,
                        }
                except Exception:
                    pass

                if not browser.is_connected() or not context.pages or all(pg.is_closed() for pg in context.pages):
                    break
                time.sleep(1.0)

            try:
                context.close()
                browser.close()
            except Exception:
                pass
            return {
                "success": False,
                "message": "Waktu login habis atau jendela ditutup sebelum login terverifikasi.",
            }
    except Exception as exc:
        return {"success": False, "message": f"Gagal meluncurkan browser desktop: {exc}"}
