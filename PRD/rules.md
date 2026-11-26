# Rules Proyek: Platform Web Scraping Harga (APS)

**Berlaku untuk:** Seluruh Pengembang, Engineer, dan AI Coding Agent (Claude, Cursor, Antigravity, Gemini)  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Dokumen Mandat Wajib Dipatuhi

---

## 1. Aturan Scraping & Kepatuhan Hukum

1. **Hanya Mengakses Halaman Publik Terbuka:**
   - Dilarang keras menembus halaman yang mewajibkan otentikasi login pembeli, proteksi 2FA, atau akun pengguna marketplace.
2. **Kepatuhan Anti-Bot & Etika Jaringan:**
   - Dilarang merancang, menginjeksi, atau menyarankan teknik bypass Cloudflare Turnstile, CAPTCHA, reCAPTCHA, atau proof-of-work bypass secara ilegal.
   - Jika suatu halaman e-commerce menerapkan proteksi bot ketat yang tidak dapat dibuka secara wajar, tandai adapter sebagai `DEGRADED / NOT_SUPPORTED` dan alihkan ke jalur alternatif (Official Affiliate API, sumber data pangan publik resmi seperti PIHPS Bank Indonesia / BPS).
3. **Pemberlakuan Delay Wajar (Polite Scraping):**
   - Wajib memberlakukan jeda acak (jitter) 3.000ms – 8.000ms antar-request ke domain yang sama.
   - Dilarang melakukan concurrent fetching agresif (>3 request bersamaan) ke satu domain marketplace dari IP yang sama.
4. **Privasi Data Pengguna:**
   - Dilarang keras mengekstraksi atau menyimpan data pribadi pembeli (nama akun reviewer, nomor telepon, alamat rumah, foto profil pelanggan).
5. **Keterlacakan Penuh (Full Auditability):**
   - Setiap baris data harga yang disimpan wajib memiliki tautan URL asli dan timestamp UTC waktu pengambilan.
6. **Penyimpanan Snapshot Mentah:**
   - Konten HTML/JSON asli wajib disimpan ke storage snapshot lokal (`/var/snapshots/aps/`) untuk pembuktian forensik dan debugging layout selector.

---

## 2. Aturan Arsitektur & Struktur Sistem

1. **Pemisahan Total Scraper vs Web Dashboard:**
   - Scraper Core adalah service Python mandiri. Web Dashboard (Laravel/FastAPI) adalah service antarmuka terpisah.
   - Keduanya HANYA berkomunikasi melalui basis data PostgreSQL dan antrean pesan Redis, DILARANG SALING MEMANGGIL KODE SECARA LANGSUNG.
2. **Satu Adapter Per Platform:**
   - Setiap e-commerce memiliki file adapter tersendiri yang mengimplementasikan kelas abstrak `BaseMarketplaceAdapter`.
   - Kerusakan atau perubahan layout pada satu platform (misal Tokopedia) tidak boleh berdampak pada platform lain (misal Shopee atau PIHPS).
3. **Pemisahan Fetcher dan Parser:**
   - Modul pengambil data (*Fetcher* - Playwright/HTTPX) dipisahkan secara struktural dari modul pemroses data (*Parser* - BeautifulSoup/Scrapling).
4. **Prinsip Fail-Safe & Idempotensi:**
   - Idempotensi ditegakkan di level job scheduler via `idempotency_key` unik pada `scrape_jobs`. Job terjadwal untuk SKU yang sama pada tanggal yang sama tidak akan dieksekusi ganda.
   - Tabel `price_history` murni *append-only* (DILARANG KERAS mengeksekusi kueri UPDATE atau DELETE pada tabel ini).
5. **Koneksi Database Terpusat:**
   - Menggunakan connection-pooling yang aman pada PostgreSQL. Seluruh perubahan skema wajib melalui file migrasi resmi terversi.

---

## 3. Konvensi Kode Python (Scraper Service)

1. **Versi & Type Hints:**
   - Wajib kompatibel dengan **Python 3.12+**.
   - Setiap fungsi dan method wajib menyertakan Type Hints lengkap (`typing.Optional`, `typing.List`, `typing.Dict`, `decimal.Decimal`).
2. **Format & Linting:**
   - Format kode menggunakan `black` (line length 100) dan `ruff` untuk linting.
3. **Manajemen Exception Eksplisit:**
   - Dilarang menggunakan `except: pass` atau menelan error secara diam-diam. Tangani exception spesifik (`TimeoutError`, `SelectorNotFound`) dan catat ke structured JSON log.
4. **Keamanan Kredensial:**
   - Dilarang keras menanamkan rahasia (DB password, Redis URI, API Key) di dalam kode sumber. Gunakan modul `pydantic-settings` atau `python-dotenv`.

---

## 4. Konvensi Struktur Direktori Proyek

```
aps/
├── docs/                      # Seluruh dokumen PRD modular (00-14, konsep, rules, roadmap)
├── scraper/                   # Service Scraper Python
│   ├── adapters/              # Satu file per platform e-commerce
│   │   ├── __init__.py
│   │   ├── base.py            # BaseMarketplaceAdapter abstract class
│   │   ├── tokopedia.py       # TokopediaAdapter
│   │   ├── shopee.py          # ShopeeAdapter
│   │   └── pihps.py           # PIHPSAdapter (Data pangan nasional)
│   ├── core/                  # Engine inti scraper
│   │   ├── engine.py          # Pipeline 5 tahap (Fetch->Parse->Validate->Normalize->Store)
│   │   ├── validator.py       # Validasi harga & deteksi anomali
│   │   ├── normalizer.py      # Normalisasi satuan (Liter, Kg) & string IDR
│   │   └── factory.py         # Adapter Registry Factory
│   ├── jobs/                  # Celery / Arq workers & beat scheduler
│   │   ├── worker.py
│   │   └── scheduler.py
│   ├── fixtures/              # File HTML mentah nyata untuk unit test parser
│   │   ├── tokopedia/
│   │   │   ├── fixture_normal.html
│   │   │   ├── fixture_discount.html
│   │   │   └── fixture_out_of_stock.html
│   │   └── shopee/
│   └── tests/                 # Test suite Pytest
│       ├── test_engine.py
│       ├── test_tokopedia_adapter.py
│       └── test_normalizer.py
├── web/                       # Web Dashboard & REST API Service
│   ├── app/
│   ├── database/migrations/   # Migrasi DDL PostgreSQL resmi
│   └── routes/api.php         # Endpoint API v1
└── docker/                    # Dockerfile & Docker Compose untuk lokal dev
```

---

## 5. Aturan Integritas Data

1. **Mata Uang & Angka Desimal:**
   - Nilai harga selalu disimpan dalam bentuk numerik murni **IDR**, tipe database `NUMERIC(15,2)`, objek Python `Decimal`. Jangan gunakan `float` untuk mata uang guna menghindari kesalahan pembulatan presisi desimal.
2. **Karakter Bersih:**
   - Semua simbol mata uang ("Rp", "IDR"), spasi, dan tanda titik/koma pemisah ribuan wajib dibersihkan sebelum masuk ke database.
3. **Standarisasi Satuan (Unit Normalization):**
   - Kode satuan resmi yang didukung basis data adalah: `'KG'`, `'LITER'`, `'PCS'`, `'GRAM'`.
   - Varian 2L, 2000ml, 2 Liter dinormalisasi ke angka desimal `2.00` dengan unit `LITER`.
   - Varian 1kg, 1000gr dinormalisasi ke angka desimal `1.00` dengan unit `KG`.
4. **Zona Waktu:**
   - Seluruh timestamp di database PostgreSQL disimpan dalam format **UTC (TIMESTAMPTZ)**. Tampilan antarmuka pengguna dikonversi ke **WIB (UTC+7)**.
5. **Data Historis Append-Only:**
   - Data harga pada tabel `price_history` tidak boleh di-UPDATE atau di-DELETE; rekaman baru selalu ditambahkan sebagai baris baru (*append-only*).

---

## 6. Aturan Kerja dengan AI Coding Agent

Bagi AI Agent yang membaca dokumen ini saat menulis atau memodifikasi kode:
1. **Disiplin Modul PRD:** Kerjakan hanya modul yang sedang diminta pengguna. Jangan melompat atau menambahkan fitur di luar lingkup dokumen PRD terkait.
2. **Konsultasi Sebelum Berasumsi:** Jika ada selector halaman atau perilaku bisnis yang tidak tercantum secara spesifik di PRD, tanyakan kepada pengguna dan jangan mengarang asumsi sendiri.
3. **Konvensi Git Commit:** Gunakan format Conventional Commits:  
   `type(scope): deskripsi singkat` (contoh: `feat(scraper): implementasi TokopediaAdapter parser`).
4. **Verifikasi Wajib Sebelum Klaim Selesai:** Setiap modifikasi kode wajib diuji terhadap file fixtures HTML atau unit test terkait sebelum mengklaim pekerjaan selesai.

---

## 7. Definition of Done (DoD)

Kode atau modul dinyatakan selesai HANYA JIKA:
- [ ] Fitur sesuai 100% dengan kriteria penerimaan (Acceptance Criteria) di PRD modul.
- [ ] Parser telah lulus pengujian unit dengan minimal 3 file HTML fixtures nyata.
- [ ] Log error terstruktur dan notifikasi telah dikonfigurasi.
- [ ] Tidak ada hardcoded secret di dalam repositori.
- [ ] Dokumen modul PRD terkait telah diperbarui jika ada penyesuaian teknis.
