"""Standalone Shopee Login Launcher (Windows Real Desktop).

Double-click LOGIN_SHOPEE.bat from Windows Explorer to open a clean browser
window directly on your desktop, scan QR / login to Shopee, and save your
authenticated session cookies for APS Web Dashboard.
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from aps.web.shopee_qr_auth import run_desktop_browser_login


def main() -> None:
    print("=" * 60)
    print("   APS - PENGHUBUNG AKUN SHOPEE OTOMATIS (SCAN QR / LOGIN)")
    print("=" * 60)
    print("\n[*] Membuka jendela login Shopee di layar Anda...")
    print("[*] Silakan Scan QR pakai aplikasi Shopee di HP atau login biasa.")
    print("[*] Jendela akan menutup otomatis setelah login berhasil (maks 3 menit).\n")

    res = run_desktop_browser_login(timeout_sec=180)
    if res.get("success"):
        print(f"[SUKSES] Akun Shopee berhasil terhubung! ({res.get('cookie_count')} cookie tersimpan)")
        if res.get("user_id"):
            print(f"[INFO] Shopee User ID (SPC_U): {res.get('user_id')}")
        print("[INFO] Anda dapat langsung menutup jendela ini dan kembali ke Dashboard APS.")
    else:
        print(f"[GAGAL] {res.get('message', 'Login Shopee belum selesai.')}")


if __name__ == "__main__":
    main()
