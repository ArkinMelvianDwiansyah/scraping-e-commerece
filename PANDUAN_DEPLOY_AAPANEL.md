# Panduan Lengkap Deploy & Update APS Intelligence di aaPanel

Dokumen ini berisi alur **terstruktur dan aman** untuk meng-upload, memasang database SQL, menghubungkan GitHub (`git clone` / `git pull`), dan menjalankan **APS Intelligence** di server **aaPanel (Linux VPS)** tanpa merusak `.env`, cookie Shopee, maupun data yang sudah tersimpan.

---

## Ringkasan Alur Kerja (Anti-Ruwet)

```
1. Lokal (Opsional): Ekspor SQL data real (Beras, Minyak, Gula, Kecap, Kopi 250g)
        │
        ▼
2. aaPanel Server: Pasang Nginx + MySQL + Python Manager -> Buat Database -> Import SQL
        │
        ▼
3. Terminal Server: git clone GitHub -> Buat .env -> pip install -r requirements.txt
        │
        ▼
4. aaPanel Web: Jalankan Uvicorn di Python Manager -> Reverse Proxy Nginx -> Aktifkan SSL
        │
        ▼
5. Update Berikutnya (Pull Request / Merge ke main): Cukup jalankan `bash deploy_aapanel.sh` + Restart
```

---

## Tahap 1 — Persiapan di Komputer Lokal (Jika Ingin Membawa Data Real yang Sudah Ada)

Jika Anda ingin data **Beras, Minyak Goreng, Gula, Kecap, Kopi Arabika 250g**, SKU, dan Kompetitor di komputer lokal ikut pindah ke server aaPanel:

1. Jalankan perintah berikut di folder `SCRAPING-APS`:
   ```powershell
   python export_mysql_for_aapanel.py
   ```
2. Perintah ini akan menghasilkan file SQL bersih (tanpa `CREATE DATABASE` / `USE` sehingga aman saat import di aaPanel):
   `backups/aapanel_scraping_aps_ready.sql`
3. *(Jika ingin mulai dari database kosong di server, lewati Tahap 1 — cukup jalankan `python setup_database.py` nanti di server.)*

---

## Tahap 2 — Persiapan Software & Database di aaPanel

Masuk ke panel **aaPanel** Anda:

1. **Install Software Wajib (Menu App Store):**
   - **Nginx** (Web Server & Reverse Proxy)
   - **MySQL 8.0 / MariaDB**
   - **Python Manager** (pastikan pilih/install **Python 3.11 atau 3.12**)

2. **Buat Database MySQL (Menu Databases &rarr; Add Database):**
   - **Database name**: `scraping_aps` *(atau nama lain sesuai pilihan Anda)*
   - **Username**: misal `scraping_aps`
   - **Password**: buat password kuat dan simpan baik-baik
   - **Access permission**: `Local server (127.0.0.1)`
   - **Charset**: `utf8mb4`

3. **Pasang / Import File SQL:**
   - **Cara A (Pakai data real dari lokal):** Di baris database `scraping_aps` pada aaPanel &rarr; klik **Import** &rarr; upload file `backups/aapanel_scraping_aps_ready.sql` &rarr; klik **Import**.
   - **Cara B (Mulai bersih):** Tidak perlu import manual sekarang; tabel & akun default (`admin@jalaninweb.com` & `sales@jalaninweb.com`) akan dibuat otomatis oleh `python setup_database.py` pada Tahap 3.

---

## Tahap 3 — Clone GitHub & Setup Environment di Server

Buka **Terminal** di aaPanel (atau SSH ke VPS):

1. **Buat folder project & Clone dari GitHub:**
   ```bash
   mkdir -p /www/wwwroot/aps-intelligence
   cd /www/wwwroot/aps-intelligence
   git clone https://github.com/ArkinMelvianDwiansyah/scraping-e-commerece.git .
   ```

2. **Buat file `.env` (Hanya dilakukan SEKALI di server):**
   ```bash
   cp .env.example .env
   nano .env
   ```
   Sesuaikan isi `.env` dengan database aaPanel yang dibuat pada Tahap 2:
   ```dotenv
   APP_ENV=production
   APP_NAME=APS - Automated Price Scraping
   DEBUG=false

   DATABASE_URL=mysql+aiomysql://USER_DB:PASSWORD_DB@127.0.0.1:3306/scraping_aps

   DEFAULT_RATE_LIMIT_DELAY_MS=4000
   SCRAPE_TIMEOUT_SECONDS=45
   DEFAULT_API_KEY=ganti_dengan_api_key_acak_yang_kuat
   API_RATE_LIMIT_PER_MINUTE=60
   ```
   *(Simpan dengan `Ctrl+O`, `Enter`, lalu keluar `Ctrl+X`.)*

3. **Install Library Python, Database Init & Chromium Playwright:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   python setup_database.py
   playwright install chromium
   playwright install-deps chromium
   ```
   > **Catatan:** Perintah `playwright install-deps chromium` memerlukan akses root/sudo agar dependency library browser Linux (libnss, libgbm, dll.) terpasang lengkap.

---

## Tahap 4 — Menjalankan Web & Menghubungkan Domain (Reverse Proxy + SSL)

1. **Jalankan Uvicorn lewat Python Manager (atau Supervisor) di aaPanel:**
   - **Path**: `/www/wwwroot/aps-intelligence`
   - **Python Version / Venv**: `/www/wwwroot/aps-intelligence/.venv`
   - **Run Mode / Command**:
     ```bash
     /www/wwwroot/aps-intelligence/.venv/bin/uvicorn aps.web.app:app --host 127.0.0.1 --port 8000 --workers 1
     ```
   - **Penting:** Gunakan `--workers 1` agar scheduler auto-scrape dan state cookie tetap sinkron.
   - Uji lokal di terminal VPS untuk memastikan server hidup:
     ```bash
     curl -I http://127.0.0.1:8000/login
     ```
     Harus muncul `HTTP/1.1 200 OK`.

2. **Buat Website & Reverse Proxy di Nginx (Menu Website &rarr; Add Site):**
   - Masukkan domain/subdomain Anda (misal `harga.domainanda.com`), **PHP version: Static / Pure Static** (karena backend pakai Python).
   - Buka pengaturan site tersebut &rarr; tab **SSL** &rarr; pasang **Let's Encrypt** + aktifkan **Force HTTPS**.
   - Buka tab **Reverse Proxy** &rarr; **Add Reverse Proxy**:
     - **Proxy Name**: `aps_uvicorn`
     - **Target URL**: `http://127.0.0.1:8000`
     - **Sent Domain**: `$host`
     - Simpan.

3. **Uji Akses Domain:**
   - Buka `https://harga.domainanda.com` di browser.
   - Login sebagai **Admin** (`admin@jalaninweb.com`) atau **Sales** (`sales@jalaninweb.com`).

---

## Tahap 5 — Alur Update Kode / Pull Request ke Server (Anti-Rusak!)

Ketika nanti ada update kode baru yang sudah di-merge (atau di-push) ke branch `main` di GitHub, **JANGAN upload manual timpa folder** karena berisiko menimpa `.env` atau cookie. Cukup ikuti alur ini:

1. **Merge perubahan / Pull Request ke branch `main` di GitHub.**
2. **Masuk ke terminal server aaPanel** lalu jalankan:
   ```bash
   cd /www/wwwroot/aps-intelligence
   bash deploy_aapanel.sh
   ```
   Script `deploy_aapanel.sh` otomatis:
   - Menjalankan `git pull --ff-only origin main`
   - Memperbarui paket di `.venv` jika `requirements.txt` bertambah
   - Menjalankan `python setup_database.py` (aman, tidak menghapus data lama — hanya menambah tabel/kolom baru bila ada)
   - **Tidak menyentuh** `.env`, `shopee_cookies.json`, `shopee_storage_state.json`, maupun isi MySQL Anda karena semuanya ada di `.gitignore`.
3. **Restart service** di **Python Manager** aaPanel (klik tombol **Restart** pada project `aps-intelligence`).

---

## Checklist Troubleshooting Cepat di aaPanel

- **Error `502 Bad Gateway` saat buka domain:** Pastikan service `uvicorn` di Python Manager statusnya **Running** pada port `8000`.
- **Error koneksi MySQL / `Access denied`:** Cek kembali `DATABASE_URL` di `.env` (pastikan password tidak mengandung karakter khusus yang belum di-URL-encode, atau hindari `#`/`@`/`/` pada password DB).
- **Shopee minta verifikasi di server VPS:** Login ke dashboard web &rarr; klik **Cookie Shopee** &rarr; Scan QR atau tempel cookie JSON aktif Anda.
