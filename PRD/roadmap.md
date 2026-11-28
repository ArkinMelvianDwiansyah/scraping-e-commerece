# Roadmap Implementasi: Platform APS (Automated Price Scraping)

**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Target Utama:** Delivery PoC untuk Jalanin Web (Minggu 1-2) & Scale Up SaaS (Bulan 2+)

---

## 1. Ikhtisar & Jadwal Fase Implementasi

```mermaid
flowchart LR
    F1["Fase 1: Foundation\n(Minggu 1)\n[Skala: L]"] --> F2["Fase 2: Core Features\n(Minggu 2)\n[Skala: L]"]
    F2 --> F3["Fase 3: Polish & Deploy\n(Minggu 3-4)\n[Skala: M]"]
    F3 --> F4["Fase 4: Enterprise Scale\n(Bulan 2+)\n[Skala: L]"]
```

---

## 2. Rincian Pekerjaan Per Fase

### Fase 1: Foundation & Engine Inti (Minggu 1)
*Fokus Utama: Setup arsitektur dasar, basis data PostgreSQL, modul otentikasi, dan mesin scraping Tokopedia tervalidasi.*

| ID Task | Nama Task & Deskripsi | Modul PRD | Estimasi | Dependensi | Kriteria Lulus (DoD) |
|---|---|:---:|:---:|:---:|---|
| **T1.1** | Inisialisasi struktur repositori, poetry/pip venv, dan migrasi DDL DB PostgreSQL | PRD 01, 02 | M | - | 10 tabel inti berhasil dibuat di database dengan UUID & indexing teruji. |
| **T1.2** | Implementasi `BaseMarketplaceAdapter` & pipeline ekstraksi 5 tahap di Scraper Core | PRD 04 | L | T1.1 | Engine mampu mengeksekusi pipeline Fetch -> Parse -> Validate -> Normalize -> Store. |
| **T1.3** | Pembuatan `TokopediaAdapter` dengan Playwright Chromium & BeautifulSoup4 | PRD 05 | L | T1.2 | Parser berhasil mengekstrak harga numerik bersih dari URL produk Tokopedia publik. |
| **T1.4** | Penyiapan HTML test fixtures Tokopedia (Normal, Diskon, Stok Habis) & Pytest suite | PRD 13 | M | T1.3 | Test suite lulus 100% dengan coverage parser ≥ 85%. |
| **T1.5** | Implementasi autentikasi web dashboard (Login session) & verifikasi API Key M2M | PRD 03 | M | T1.1 | Login admin/user berfungsi dan request ber-header `X-API-Key` terverifikasi. |

---

### Fase 2: Core Business Features & PoC Jalanin Web (Minggu 2)
*Fokus Utama: Manajemen Watch Items, integrasi antrean job subuh, penyajian tabel harga, ekspor CSV, dan API siap konsumsi ERP.*

| ID Task | Nama Task & Deskripsi | Modul PRD | Estimasi | Dependensi | Kriteria Lulus (DoD) |
|---|---|:---:|:---:|:---:|---|
| **T2.1** | CRUD Antarmuka & API Modul Produk Pantauan (Watch Items) dengan batasan kuota | PRD 06 | M | T1.1, T1.5 | User Jalanin Web dapat menambah, mengedit, menonaktifkan produk acuan via web dan API. |
| **T2.2** | Integrasi antrean pesan Redis & Celery/Arq worker daemon | PRD 01, 04 | L | T1.2, T2.1 | Pemicu scraping berjalan secara asinkron tanpa memblokir respon HTTP web. |
| **T2.3** | Penyajian tabel Hasil Scraping interaktif dengan indikator kesegaran data (Freshness) | PRD 07, 12 | M | T2.2 | Data harga terbaru tampil rapi dengan badge warna waktu dan harga per liter/kg. |
| **T2.4** | Pembangunan Generator Ekspor CSV/XLSX streaming dengan encoding UTF-8 BOM | PRD 08 | S | T2.3 | File CSV berhasil diunduh dan terbuka sempurna di Microsoft Excel Windows tanpa cacat. |
| **T2.5** | Implementasi katalog endpoint RESTful API v1 (`/products`, `/prices`, `/results`) | PRD 09 | L | T2.1, T2.3 | Payload JSON terstandarisasi berhasil dikonsumsi oleh skrip simulasi ERP Jalanin Web. |
| **T2.6** | Pengujian integrasi end-to-end (E2E) seluruh alur PoC | PRD 13 | M | T2.1-T2.5 | **MILESTONE PoC TERCAPAI:** Sistem siap didemonstrasikan ke manajemen Jalanin Web. |

---

### Fase 3: Stabilisasi, Polish & Produksi VPS (Minggu 3-4)
*Fokus Utama: Penambahan adapter Shopee, sumber pangan resmi PIHPS, alerting Telegram, dan deployment ke VPS aaPanel.*

| ID Task | Nama Task & Deskripsi | Modul PRD | Estimasi | Dependensi | Kriteria Lulus (DoD) |
|---|---|:---:|:---:|:---:|---|
| **T3.1** | Pengembangan `ShopeeAdapter` & mitigasi anti-bot headless browser | PRD 05 | L | T1.2 | Ekstraksi produk publik Shopee beroperasi stabil dengan rate limiter ramah. |
| **T3.2** | Integrasi adapter sumber data acuan pangan nasional PIHPS Bank Indonesia | PRD 05 | M | T1.2 | Sistem dapat mengambil harga pasar acuan pemerintah sebagai pembanding. |
| **T3.3** | Integrasi bot alert Telegram & email notifikasi kegagalan adapter | PRD 10 | S | T2.2 | Alert langsung terkirim jika adapter mengalami kegagalan 3x berturut-turut. |
| **T3.4** | Setup VPS Ubuntu 22.04 LTS di aaPanel, konfigurasi Nginx SSL, systemd daemons | PRD 14 | L | T2.6 | Sistem live di domain produksi dengan uptime terjamin dan auto-restart daemon. |

---

### Fase 4: Skalabilitas Komersial & Multi-Tenant SaaS (Bulan 2+)
*Fokus Utama: Visualisasi analitik grafik tren, impor masal Excel, admin panel backoffice, dan AI product matching.*

| ID Task | Nama Task & Deskripsi | Modul PRD | Estimasi | Dependensi | Kriteria Lulus (DoD) |
|---|---|:---:|:---:|:---:|---|
| **T4.1** | Grafik visualisasi time-series interaktif 30/90 hari dengan overlay PIHPS | PRD 07, 12 | M | T2.3, T3.2 | User dapat melihat tren grafik naik-turun harga per komoditas secara visual. |
| **T4.2** | Fitur Impor Masal (Bulk Import) via spreadsheet Excel dengan validasi baris | PRD 08 | M | T2.1 | Pendaftaran 50 produk sekaligus dapat diproses dalam waktu < 10 detik. |
| **T4.3** | Panel Admin Backoffice lengkap (manajemen user, kuota, inspeksi snapshot) | PRD 11 | L | T1.5, T3.4 | Admin JalaninWeb dapat mengelola seluruh tenant dan memantau health sistem via GUI. |
| **T4.4** | AI Semantic Matching Produk lintas e-commerce | PRD 04, 05 | L | T3.1, T4.1 | Menyamakan SKU otomatis (misal mencocokkan listing varian minyak goreng antar-toko). |
| **T4.5** | Webhook Push Notifier ke ERP klien | PRD 09 | M | T2.5 | Data harga otomatis di-push ke endpoint ERP Jalanin Web setiap kali scraping selesai. |

---

## 3. Matriks Risiko & Rencana Mitigasi

| Risiko Potensial | Dampak | Peluang | Rencana Mitigasi Konkret |
|---|:---:|:---:|---|
| **Perubahan Struktur HTML Tokopedia/Shopee** | Tinggi | Tinggi | - Adapter terisolasi per platform.<br/>- Penyimpanan raw snapshot otomatis.<br/>- Unit test fixtures untuk mendeteksi breaking change.<br/>- Alert Telegram instan ke tim engineer. |
| **Pemblokiran IP Server (Rate Limiting/Bot Ban)** | Tinggi | Sedang | - Jeda acak (jitter) 4–8 detik antar request.<br/>- Pembatasan volume harian.<br/>- Opsi rotasi residential proxy untuk fase skala besar.<br/>- Jalur fallback data resmi PIHPS. |
| **Keterlambatan Integrasi ERP Klien** | Sedang | Rendah | - Desain API berstandar JSON OpenAPI baku.<br/>- Disediakan fallback ekspor CSV/XLSX manual jika tim IT klien belum siap memprogram konektor API. |

---

## 4. Milestone & Tanggal Kunci (Timeline Delivery)

- 🎯 **Milestone 1 (Akhir Minggu 1):** Scraper Engine & Parser Tokopedia Teruji (0 Error pada Test Fixtures).
- 🎯 **Milestone 2 (Akhir Minggu 2):** **PoC Final Siap Uji Jalanin Web** (Web Dashboard, Penjadwalan, Ekspor CSV, REST API).
- 🎯 **Milestone 3 (Akhir Minggu 4):** Produksi VPS aaPanel Live dengan Tokopedia, Shopee, PIHPS & Monitoring Alert.
- 🎯 **Milestone 4 (Bulan 2):** Rilis Fitur Grafik Analitik & Siap Onboarding Tenant Tambahan.
