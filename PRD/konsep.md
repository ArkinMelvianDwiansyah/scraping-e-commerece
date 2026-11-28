# Konsep Produk: APS (Automated Price Scraping)

**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Draf Final Siap Eksekusi  
**Inisiator:** JalaninWeb (Arkin)

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan arah produk, positioning bisnis, model operasional, dan parameter kelayakan ekonomi untuk platform **APS (Automated Price Scraping)**. APS dirancang sebagai solusi intelligence harga komoditas dan produk e-commerce berbasis data publik terstruktur untuk kebutuhan supply chain, procurement B2B (seperti Jalanin Web), dan analis pasar komersial.

---

## 1. Identitas Produk dan Naming

### 1.1 Opsi Nama Produk
Berikut 5 kandidat nama kerja produk:
1. **APS (Automated Price Scraping / Arkin Price Sentinel)** - *(Rekomendasi Utama)*: Ringkas, fungsional, berorientasi B2B enterprise, dan mudah diucapkan.
2. **HargaPedia / PantauHarga Enterprise**: Fokus pada lokalisasi pasar Indonesia dan kejelasan kategori produk.
3. **PricePulse B2B**: Modern, menekankan aspek pemantauan tren ritme pergerakan harga real-time.
4. **SupplyTrack Intelligence**: Menyoroti fokus vertikal ke tim supply chain dan procurement manufaktur/FMCG.
5. **KargoHarga Engine**: Berorientasi data logistik dan bahan baku komoditas.

### 1.2 Satu Kalimat Nilai (Value Proposition)
> *"Platform intelligence harga e-commerce otomatis yang memberikan visibilitas tren harga bahan pokok dan komoditas secara konsisten langsung ke sistem ERP Anda tanpa risiko operasional manual."*

---

## 2. Masalah yang Diselesaikan (Problem & Impact)

| ID | Masalah Nyata di Lapangan | Dampak Bisnis Tanpa APS | Solusi Konkret APS |
|---|---|---|---|
| P-01 | **Pengecekan Manual Berulang:** Tim procurement membuka belasan tab marketplace setiap pagi untuk cek harga sembako/bahan baku. | Menghabiskan 2–4 jam/orang/hari, human error dalam pencatatan angka, rawan terlewat saat harga berfluktuasi. | Scraping terjadwal otomatis (cron/worker) di jam-jam non-sibuk dengan ekstraksi data terstandar. |
| P-02 | **Hilangnya Riwayat Tren:** Spreadsheet manual hanya mencatat harga snapshot hari itu tanpa histori terstruktur. | Negosiasi vendor lemah karena tidak memiliki data tren historis kenaikan/penurunan harga pasar. | Penyimpanan *time-series append-only* di database PostgreSQL dengan tracking harga terendah/tertinggi/rata-rata. |
| P-03 | **Silo Data (Tidak Terintegrasi):** Data e-commerce terisolasi dan harus disalin ulang ke ERP perusahaan. | Keterlambatan keputusan purchasing, inkonsistensi nama SKU antara marketplace dan ERP internal. | Penyediaan RESTful API JSON standar industri dengan API Key, webhook otomatis, dan fallback ekspor CSV/XLSX. |
| P-04 | **Data Sampah & Anomali:** Promosi palsu, harga varian palsu (misal: harga Rp1.000 untuk packing bubble wrap), dan toko penipu. | Pembelian salah perkiraan, kalkulasi margin produksi terganggu. | Engine validasi otomatis: deteksi anomali lonjakan (>50%), filter kata kunci varian dummy, dan normalisasi satuan. |
| P-05 | **Fragility Web Scraper Tradisional:** Script scraping biasa cepat mati karena perubahan selector e-commerce atau proteksi bot. | Pipeline data terputus berhari-hari tanpa disadari tim bisnis. | Isolasi adapter modular per platform, fallback multi-endpoint, headless browser resilience, dan monitoring health check instan. |

---

## 3. Target User & Segmentasi Pasar

| Segmen | Profil Pengguna | Kebutuhan Kunci | Skenario Pemakaian Utama |
|---|---|---|---|
| **Procurement & Purchasing B2B (Primer)** | Manajer Pembelian Jalanin Web & perusahaan sejenis (FMCG, HoReCa, Manufaktur Makanan) | Data harga acuan bahan baku (minyak goreng, telur, terigu, gula) dari toko resmi & grosir. | Membandingkan penawaran supplier konvensional dengan harga pasar e-commerce sebelum PO dirilis. |
| **Finance & Cost Control (Sekunder)** | Tim Keuangan & Budgeting | Prediksi inflasi bahan baku, pelaporan tren bulanan, audit pengadaan. | Mengunduh rekap bulanan CSV/XLSX untuk audit kewajaran harga belanja perusahaan. |
| **Supply Chain & Inventory Strategist** | Perencana Pasokan | Identifikasi stok langka, gejolak harga regional di berbagai kota besar. | Mengamati pergerakan harga toko di Jakarta, Surabaya, Semarang, dan Medan. |
| **Pemilik Toko Grosir / Reseller Online** | Pedagang skala menengah yang menjual di marketplace | Menjaga daya saing harga jual agar tidak terlalu mahal atau boncos. | Menerima notifikasi harian saat kompetitor menurunkan harga produk serupa. |

---

## 4. Positioning Produk

```
Tinggi ▲
       │                                     ★ APS (Automated Price Scraping)
       │                                       (Enterprise-ready, API-first,
       │                                        Data Validated, Self-hosted/SaaS)
Otomasi│
 & API │
Integrasi
       │
       │     [Ekstensi Browser Manual]
       │     (Gratis, tapi lokal & manual)     [Jasa Scraper Freelance Sekali Jadi]
       │                                       (Rawan rusak, tanpa maintenance)
       │────────────────────────────────────────────────────────────────────────►
Rendah │ Cek Manual Copy-Paste                Layanan Riset Data Agensi Besar
       │ (Lambat, rawan human-error)           (Sangat mahal, Rp50jt+/bulan)
       ▼
       Rendah ──────────────── Keandalan & Struktur Data ──────────────── Tinggi
```

- **Vs. Pengecekan Manual:** APS menghemat 95% waktu kerja manual dan memberikan riwayat harga tanpa terputus.
- **Vs. Ekstensi Browser Gratis:** APS berjalan di server/cloud independen 24/7 tanpa perlu komputer user menyala, dan menyediakan API langsung ke ERP.
- **Vs. Script Freelance Sekali Jadi:** APS memiliki arsitektur modular dengan database time-series, adapter terisolasi, retry queue, dan alert monitoring saat UI e-commerce berubah.
- **Vs. Data Provider Global (Octoparse/BrightData API):** APS dispesialisasikan untuk ekosistem lokal e-commerce Indonesia (Tokopedia, Shopee) dengan normalisasi mata uang IDR dan satuan lokal (liter, kg, pack, dus).

---

## 5. Prinsip Desain Inti

1. **Stabilitas & Konsistensi di Atas Kelengkapan (Reliability Over Completeness):** Lebih baik mendapatkan 5 field krusial (Nama, Harga Bersih, URL, Toko, Waktu) dengan tingkat keberhasilan 99% daripada mencoba mengekstrak 30 field yang mudah rusak oleh pergeseran layout CSS e-commerce.
2. **Pemisahan Tegas Scraper Core vs Web Dashboard:** Scraper engine dibangun sebagai service independen (Python Playwright/Worker). Web front-end/API hanya bertindak sebagai pengendali job dan penyaji data. Scraper dapat dijalankan, di-debug, dan diuji secara mandiri via CLI.
3. **Arsitektur Satu Adapter Per Marketplace:** Setiap platform e-commerce memiliki file adapter tersendiri yang mengimplementasikan *Base Marketplace Interface*. Jika algoritma Tokopedia berubah, adapter Shopee tidak terpengaruh sama sekali.
4. **Hanya Mengakses Halaman Publik Terbuka:** Sistem dilarang keras menembus akun ber-login, membobol CAPTCHA agresif, atau mengekstraksi data privat pembeli. Jika halaman terproteksi bot ketat, sistem menggunakan jalur resmi (Affiliate/Public API) atau sumber acuan pangan nasional alternatif (PIHPS/BPS).
5. **Keterlacakan Penuh (Full Auditability & Raw Snapshot):** Setiap angka harga yang masuk ke database harus memiliki bukti timestamp pengambilan, URL sumber, dan snapshot HTML/JSON mentah untuk kebutuhan investigasi jika terjadi sengketa angka.

---

## 6. Ruang Lingkup: PoC vs Tahap 2

| Dimensi | Fase PoC (Target 1-2 Minggu) | Fase Tahap 2 (Ekspansi & Komersialisasi) |
|---|---|---|
| **Platform Target** | Tokopedia (halaman publik produk/toko resmi) & Sumber Cadangan PIHPS | Shopee, Blibli, Bukalapak, TikTok Shop |
| **Kapasitas Produk** | 5 – 20 SKU bahan pokok terdaftar (minyak, beras, gula, telur) | 500 – 10.000+ SKU per tenant multi-kategori |
| **Frekuensi Scraping** | Terjadwal 1x sehari (pukul 06:00 WIB) + 1x pemicu manual via tombol UI | Pilihan per jam, harian, mingguan, kustom cron |
| **Output Data** | REST API JSON standar + Export CSV/Excel flat file | Webhook push real-time, integrasi SAP/Odoo/Jurnal, BI Connector |
| **Manajemen User** | Single-tenant (1 akun admin JalaninWeb + 1 akun tim Jalanin Web) | Multi-tenant SaaS, RBAC (Admin, Procurement, Finance, Viewer) |
| **Visualisasi UI** | Tabel data harga terbaru, filter marketplace, status job scraping | Grafik time-series interaktif, chart perbandingan vendor, heatmap harga |
| **Notifikasi** | Simple Telegram bot / Email log error | WhatsApp Gateway bisnis (alert lonjakan harga & kegagalan adapter) |
| **AI Matching** | Exact SKU Match & Normalisasi RegEx manual | Semantic Vector AI Matching (mencocokkan "Bimoli 2L" vs "Minyak Goreng Bimoli Pouch 2000 ml") |

---

## 7. Batasan Sistem (Di Luar Lingkup Proyek)

Sistem APS **TIDAK** mencakup hal-hal berikut:
- Tidak melakukan transaksi pembelian, checkout keranjang otomatis, atau pembayaran atas nama pengguna.
- Tidak mengambil data pribadi pengguna e-commerce (nama pembeli, nomor HP pelanggan, alamat ulasan pribadi).
- Tidak memanipulasi rating atau komentar di platform e-commerce manapun.
- Tidak menjamin 100% uptime bila platform e-commerce melakukan pemblokiran IP subnet skala penuh (mitigasi dilakukan dengan rate limit wajar dan opsi proxy pool).

---

## 8. Model Bisnis & Skema Monetisasi

### 8.1 Model A: Enterprise Solution Sekali Jadi (Dedicated Project untuk Jalanin Web)
- **Biaya Implementasi (Setup Fee):** Pembangunan sistem, setup VPS, integrasi API ke ERP internal, penyesuaian SKU katalog pangan.
- **Biaya Pemeliharaan (SLA Maintenance Retainer):** Biaya bulanan untuk update adapter ketika struktur e-commerce berubah, monitoring server, dan backup rutin.

### 8.2 Model B: Multi-Tenant SaaS (Langganan Berlangganan)
| Paket | Target User | Batas Produk | Frekuensi | Output | Estimasi Harga |
|---|---|---|---|---|---|
| **Starter** | UMKM / Toko Online | Max 25 SKU | 1x Sehari | Dashboard + CSV | Rp 299.000 / bln |
| **Business** | Distributor / Supplier | Max 100 SKU | 2x Sehari | Dashboard + CSV + API (60 req/min) | Rp 990.000 / bln |
| **Enterprise (Jalanin Web)** | Korporasi / Pabrik | Max 500 SKU | Fleksibel (Hourly/Custom) | Custom ERP Webhook + Dedicated IP + Support Prioritas | Mulai Rp 3.500.000 / bln |

---

## 9. Metrik Keberhasilan Terukur

| Metrik | Definisi & Formula | Target PoC | Target Produksi (SaaS) |
|---|---|---|---|
| **Scrape Success Rate** | `(Job Sukses / Total Job Eksekusi) * 100%` | ≥ 90% | ≥ 98% |
| **Price Data Accuracy** | Sampel audit manual: harga di DB sama persis dengan harga listing publik | 100% akurat | 99.8% akurat |
| **Job Execution Time** | Rata-rata waktu scraping per SKU | < 15 detik/SKU | < 8 detik/SKU |
| **System Uptime** | API dan dashboard availability | ≥ 98% | ≥ 99.5% |
| **ERP Ingestion Readiness**| Payload API JSON dapat langsung dibaca skrip konsumsi ERP Jalanin Web | Lolos uji integrasi | Zero-breakage contract |

---

## 10. Pertanyaan Terbuka & Keputusan Strategis
- [x] **Stack Web:** Disepakati kombinasi arsitektur terpisah — Python Worker untuk Scraper, dan Web Dashboard modern (Laravel 11 + Livewire/Alpine ATAU Next.js/FastAPI) yang terhubung ke PostgreSQL.
- [ ] **Akses Jaringan Jalanin Web:** Apakah server ERP Jalanin Web membutuhkan whitelist IP statis dari VPS APS? *(Perlu verifikasi tim IT Jalanin Web)*.
- [ ] **Katalog SKU Awal:** Daftar 10 link produk acuan pertama dari Jalanin Web untuk kalibrasi adapter tahap awal.
