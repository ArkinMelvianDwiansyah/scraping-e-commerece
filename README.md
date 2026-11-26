# APS Intelligence — E-Commerce Price Scraping & Market Analytics

Platform intelijen harga berbasis **FastAPI + Jinja2 + Tailwind CSS + Chart.js + SQLAlchemy (MySQL / SQLite)** untuk memantau dan membandingkan harga komoditas di **Tokopedia** dan **Shopee**.

## Fitur Utama

- **Otentikasi & Role-Based Access (`Admin` & `Sales`)**: Halaman `/login` dengan manajemen sesi database (`user_sessions`).
- **Pencarian Keyword & Komparasi Pasar (`/comparator`)**: Pencarian real-time multi-platform (Tokopedia & Shopee) dengan filter kata wajib (termasuk pencocokan varian satuan seperti `250g` / `250 gr` / `250 gram`), filter kata negatif, rentang harga, target satuan, normalisasi harga per satuan (`Rp/KG`, `Rp/Liter`, `Rp/PCS`), serta modal detail produk 7 pilar.
- **Katalog Produk Internal / SKU (`/own-products`)**: Manajemen SKU acuan internal beserta harga pokok, harga jual target, minimum margin, dan upload CSV massal.
- **Riset Pasar Tersimpan (`/research-runs`)**: Arsip permanen hasil pencarian pasar lengkap dengan statistik min, P25, median, P75, max, dan ekspor CSV.
- **Tren Harga & Analitik Kompetitor (`/analytics`)**: Visualisasi Chart.js berbasis data asli (Perbandingan Kompetitor vs Garis Harga SKU, Tren Median & P25-P75, Kuadran Daya Saing C6, serta Sebaran Kota C8).
- **Profil Kompetitor (`/competitors`) & Pantauan Rutin (`/watch-items`)**: Pemetaan toko lawan (termasuk penandaan Bintang `★` & Official Store) serta pemantauan URL produk berkala dengan deteksi alert (`/alerts`).
- **Panduan Interaktif (`/tutorial`)**: Tutorial langkah demi langkah dengan screenshot asli, studi kasus alur tambah komoditas baru, dan tur spotlight menu kiri.

## Prasyarat

- Python 3.11+
- Node.js & npm (untuk build Tailwind CSS lokal)
- Playwright Chromium (untuk fallback scraping & QR login Shopee)
- MySQL 8.x / MariaDB atau SQLite (default)

## Instalasi & Setup Cepat

1. **Siapkan environment Python dan install dependensi:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   playwright install chromium
   ```
   *(Jika memakai MySQL, pastikan driver seperti `aiomysql` dan `pymysql` terpasang.)*

2. **Install & build Tailwind CSS lokal:**
   ```bash
   npm install
   npm run build:css
   ```

3. **Konfigurasi environment:**
   Salin `.env.example` menjadi `.env` lalu sesuaikan `DATABASE_URL` dan kunci keamanan Anda:
   ```bash
   cp .env.example .env
   ```

4. **Inisialisasi database & akun default (`ADMIN` & `SALES`):**
   ```bash
   python setup_database.py
   ```

5. **Jalankan server dashboard:**
   ```bash
   uvicorn aps.web.app:app --host 127.0.0.1 --port 8000
   ```
   Buka `http://127.0.0.1:8000` di browser.

## Menjalankan Pengujian

Test suite terisolasi ke database SQLite sementara melalui `aps/scraper/tests/conftest.py`:

```bash
python -m pytest aps/scraper/tests -v
```

## Deploy ke Server (aaPanel)

Panduan lengkap instalasi, import SQL, Reverse Proxy Nginx, dan update aman (`git pull`) di server Linux aaPanel tersedia di [PANDUAN_DEPLOY_AAPANEL.md](./PANDUAN_DEPLOY_AAPANEL.md).
