# PRD 05: Spesifikasi Adapter E-Commerce & Sumber Data Alternatif

**Kode Dokumen:** APS-PRD-05  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Web Extraction Specialist

---

## Ringkasan Eksekutif
Dokumen ini merinci spesifikasi teknis adapter untuk target platform e-commerce utama di Indonesia, dengan fokus awal pada **Tokopedia** dan **Shopee**, serta integrasi **Sumber Data Acuan Pangan Nasional (PIHPS Bank Indonesia & BPS)** sebagai sumber cadangan resmi untuk kebutuhan pemantauan harga sembako Jalanin Web. Setiap platform dilengkapi analisis pola URL, keandalan field, kebutuhan JavaScript rendering, mitigasi risiko anti-bot, dan rencana kontingensi.

---

## 1. Adapter Tokopedia (Target Utama PoC)

### 1.1 Karakteristik Teknis
- **Domain:** `https://www.tokopedia.com`
- **Tipe Halaman:** React Single Page Application (SPA) dengan Server-Side Rendering (SSR) awal.
- **Kebutuhan Rendering:** Memerlukan Playwright Chromium headless untuk mengeksekusi hydration JavaScript dan memuat komponen harga dinamis / varian.
- **Tingkat Akses Publik:** Sangat ramah untuk halaman produk langsung (`/nama-toko/nama-produk`) tanpa memerlukan login.

### 1.2 Pola URL yang Didukung
- Halaman Produk Langsung: `https://www.tokopedia.com/{shop_slug}/{product_slug}`
- Halaman Pencarian Publik: `https://www.tokopedia.com/search?q={keyword}&navsource=home`

### 1.3 Pemetaan Field & Tingkat Keandalan

| Field Target | Metode Ekstraksi [PERLU DIVERIFIKASI] | Tingkat Keandalan | Catatan Penanganan |
|---|---|:---:|---|
| **Nama Produk** | Tag `h1[data-testid="lblPDPDetailProductName"]` atau meta `og:title` | Tinggi (98%) | Bersihkan dari embel-embel toko di akhir string. |
| **Harga Saat Ini** | Element `[data-testid="lblPDPDetailProductPrice"]` | Sangat Tinggi (99%) | Angka bersih dibersihkan dari "Rp" dan tanda titik pemisah ribuan. |
| **Harga Coret** | Element `[data-testid="lblPDPDetailProductSlashPrice"]` | Sedang (85%) | Hanya muncul jika produk sedang diskon. Default `None` jika tidak ada. |
| **Persen Diskon**| Element `[data-testid="lblPDPDetailProductDiscountPercentage"]` | Sedang (85%) | Contoh: "15%" -> Desimal `15.00`. |
| **Jumlah Terjual**| Element `[data-testid="lblPDPDetailProductSoldCounter"]` | Tinggi (90%) | Format teks "Terjual 1 rb+" dinormalisasi menjadi integer `1000`. |
| **Rating & Ulasan**| Tag `[data-testid="lblPDPDetailProductRatingNumber"]` | Tinggi (92%) | Ekstrak float, contoh: "4.9". |
| **Nama Toko** | Element `[data-testid="llbPDPFooterShopName"]` atau link toko | Tinggi (95%) | Digunakan untuk mencatat penjual resmi. |
| **Lokasi Toko** | Element `[data-testid="lblPDPFooterShopLocation"]` | Sedang (80%) | Contoh: "Jakarta Selatan", "Surabaya". |
| **Status Stok** | Kondisi tombol "Beli Sekarang" / class disabled | Tinggi (95%) | Jika tombol disabled atau bertuliskan "Stok Habis" -> `OUT_OF_STOCK`. |

### 1.4 Mitigasi Anti-Bot Tokopedia
- Terapkan delay acak (jitter) 4–8 detik antar-halaman.
- Nonaktifkan tanda navigator webdriver pada Playwright (`--disable-blink-features=AutomationControlled`).
- Gunakan header browser stealth lengkap (`Sec-Ch-Ua`, `Sec-Fetch-Dest`, `Upgrade-Insecure-Requests`).
- Jangan mengekstrak lebih dari 30 produk berturut-turut dari satu alamat IP dalam tempo < 10 menit.

### 1.5 Engine Komparasi Massal (Bulk Market Search) & Anti-Spam Relevansi
Untuk kebutuhan analisis pasar dan intelijen kompetitor, adapter Tokopedia mendukung mode pencarian massal (Bulk Search):
1. **Endpoint Ekstraksi:** Integrasi langsung dengan API internal Tokopedia `SearchProductQueryV4` via Playwright APIRequestContext, mengekstrak 30 hingga 100 produk sekaligus secara instan (< 3 detik).
2. **Filter Relevansi Pangan & Anti-Spam:**
   - Deteksi komoditas otomatis mengarahkan query ke subkategori resmi komoditas (contoh: komoditas beras dipetakan ke `sc=2733` yang mencakup 26.000+ produk beras murni).
   - Filter token non-komoditas otomatis menyingkirkan produk aksesoris yang sering memanfaatkan kata kunci komoditas untuk SEO (misal: "baskom cuci beras", "dispenser beras", "karung beras", "tas jali", "jarum goni").
3. **Kalkulasi & Ekspor Otomatis:**
   - Normalisasi otomatis kuantitas dan satuan produk (`normalize_unit`) menghasilkan harga per satuan bersih (`Rp / Kg` atau `Rp / Liter`).
   - Ekspor otomatis ke file CSV berformat UTF-8 BOM (`hasil_komparasi_harga.csv`) agar dapat langsung dibuka dan dianalisis di Microsoft Excel tanpa masalah encoding.
   - Ekspor komprehensif ke `hasil_scrape_terakhir.json`.

---

## 2. Adapter Shopee Indonesia (Fase 1 Lanjutan)

### 2.1 Karakteristik Teknis
- **Domain:** `https://shopee.co.id`
- **Tipe Halaman:** Client-Side Heavy SPA. Sangat bergantung pada API GraphQL/REST internal Shopee.
- **Kebutuhan Rendering:** Halaman produk publik Shopee memiliki proteksi fingerprinting yang lebih ketat dibanding Tokopedia.
- **Tingkat Akses Publik:** Halaman produk dapat diakses, namun seringkali memerlukan bypass cookie awal atau konsumsi endpoint API internal ber-signature publik.

### 2.2 Pola URL yang Didukung
- Halaman Produk: `https://shopee.co.id/{product_name}-i.{shop_id}.{item_id}`

### 2.3 Pemetaan Field & Tingkat Keandalan

| Field Target | Metode Ekstraksi [PERLU DIVERIFIKASI] | Tingkat Keandalan | Catatan Penanganan |
|---|---|:---:|---|
| **Nama Produk** | Element `div.page-product__breadcrumb` atau `div._44qnta` | Sedang (85%) | Selector class di Shopee menggunakan hash dinamis yang sering berubah. |
| **Harga Saat Ini** | Element `div.G27ShH` atau `div.pqTWkA` | Sedang (85%) | Deteksi rentang harga (misal: "Rp30.000 - Rp45.000"); pilih harga acuan varian utama. |
| **Nama & Kota Toko**| Section seller information | Sedang (80%) | Lokasi biasanya berupa "KOTA JAKARTA PUSAT". |

### 2.4 Jalur Alternatif Shopee
- **Rekomendasi Kontingensi:** Jika scraping DOM HTML Shopee terkena proteksi bot agresif, sistem mengalihkan pengambilan ke **Shopee Open Platform API / Affiliate Product API** menggunakan API Key resmi atau membatasi pemantauan toko resmi (*Shopee Mall*) melalui web view terkontrol.

---

## 3. Sumber Data Acuan Pangan Nasional (PIHPS & BPS)

Sebagai pemenuhan kebutuhan khusus klien **Jalanin Web** untuk pemantauan bahan pokok strategis (minyak goreng curah/kemasan, telur ayam, gula pasir, beras medium/premium):

### 3.1 Portal PIHPS (Pusat Informasi Harga Pangan Strategis Nasional - Bank Indonesia)
- **URL Acuan:** `https://www.bi.go.id/hargapangan` atau data agregat hargapangan.id
- **Keunggulan:**
  - 100% data resmi pemerintah Republik Indonesia.
  - Bebas dari proteksi anti-bot komersial agresif.
  - Memuat harga riil pasar tradisional dan pasar modern per provinsi dan per kabupaten/kota setiap hari kerja pukul 09:00 WIB.
- **Implementasi Adapter `PIHPSAdapter`:**
  - Mengambil data agregat harian komoditas target via HTTP request ringan (HTTPX).
  - Menyediakan nilai harga pembanding (*benchmark price*) nasional untuk dikomparasikan dengan harga e-commerce komersial.

---

## 4. Checklist Penambahan Adapter Marketplace Baru

Bagi developer atau AI Coding Agent yang menambahkan adapter baru (misal `BukalapakAdapter`, `BlibliAdapter`):
- [ ] Buat file baru di `aps/scraper/adapters/{slug}_adapter.py`.
- [ ] Implementasikan subclass dari `BaseMarketplaceAdapter`.
- [ ] Buat minimal 3 file HTML fixtures di `aps/scraper/fixtures/{slug}/` (normal, diskon, stok habis).
- [ ] Tulis unit test parser di `aps/scraper/tests/test_{slug}_adapter.py` dengan target coverage 100% pada fungsi `parse()`.
- [ ] Daftarkan adapter baru ke Adapter Registry Factory di `aps/scraper/core/factory.py`.
- [ ] Jalankan seeder database untuk menambahkan baris marketplace ke tabel `marketplaces`.

---

## 5. Pertanyaan Terbuka Dokumen 05
- [ ] Apakah Jalanin Web memprioritaskan toko kategori Official Store saja di Tokopedia untuk menjamin keaslian barang? *(Rekomendasi: Tambahkan opsi filter 'Hanya Toko Resmi' pada pengaturan Watch Item)*.
