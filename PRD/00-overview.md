# PRD 00: Overview & Landasan Proyek APS

**Kode Dokumen:** APS-PRD-00  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Product Manager / Lead Architect

---

## Ringkasan Eksekutif
Dokumen ini merupakan gerbang utama spesifikasi fungsional dan teknis untuk sistem **APS (Automated Price Scraping)**. Dokumen ini mendefinisikan glosarium standar industri, memetakan seluruh arsitektur dokumen modular (00–14), menetapkan batasan ruang lingkup, serta menyepakati aturan pelabelan kebutuhan agar implementasi oleh AI Coding Agent dan tim engineer berjalan presisi tanpa ambiguitas.

---

## 1. Glosarium Istilah Teknis

| Istilah | Definisi Kontekstual dalam Proyek APS |
|---|---|
| **Watch Item** | Entitas produk tunggal atau kelompok kata kunci yang didaftarkan pengguna untuk dipantau harganya secara berkala. |
| **Adapter** | Modul kode Python independen yang bertugas berkomunikasi dengan platform tertentu (misal TokopediaAdapter, ShopeeAdapter) untuk mengambil dan mem-parse data. |
| **Scraper Core** | Mesin pusat yang mengatur eksekusi job, orkestrasi browser Playwright, validasi data, normalisasi, dan penulisan ke database. |
| **Raw Snapshot** | Salinan data mentah (HTML utuh atau JSON payload asli) dari halaman e-commerce saat diekstraksi, disimpan untuk pembuktian audit dan debugging jika UI berubah. |
| **Headless Browser** | Browser Chromium/WebKit yang dijalankan tanpa antarmuka grafis di server untuk mengeksekusi JavaScript modern pada Single Page Application (SPA). |
| **Price Anomaly** | Perubahan harga drastis di luar batas normal (misal >50% naik/turun dalam satu siklus pengambilan) yang otomatis ditandai untuk verifikasi sebelum mengontaminasi grafik tren. |
| **Unit Normalization** | Proses standarisasi satuan produk (misal: "2000 ml", "2 Liter", "2L" diubah menjadi standar basis `2.00` dengan unit `LITER`). |
| **Job Queue** | Antrean kerja terdistribusi (Redis + Celery/Arq) yang mengatur jadwal dan antrean scraping secara non-blocking dan toleran terhadap kegagalan. |
| **Idempotency** | Sifat operasi di mana eksekusi berulang terhadap job yang sama pada timestamp yang sama tidak akan menduplikasi baris riwayat data harga. |
| **Rate Limiter** | Mekanisme pembatas laju request HTTP/browser untuk menjaga agar scraping tetap ramah dan tidak memicu proteksi throttling dari web target. |
| **ERP (Enterprise Resource Planning)**| Sistem informasi internal perusahaan klien (Jalanin Web) yang mengonsumsi data harga terstruktur via API endpoint APS. |
| **RBAC (Role-Based Access Control)** | Pembatasan hak akses sistem berdasarkan peran pengguna (Admin, User/Client, Read-Only Viewer). |
| **Affiliate/Public API Fallback** | Jalur integrasi data resmi atau alternatif ketika halaman scraping publik mengalami proteksi bot tingkat tinggi. |
| **Dead-Letter Queue (DLQ)** | Antrean penyimpanan job scraping yang telah gagal berulang kali setelah batas retry maksimal untuk diinvestigasi oleh teknisi. |
| **DoD (Definition of Done)** | Kriteria ketat yang wajib dipenuhi sebelum suatu fitur atau kode dianggap selesai secara formal. |

---

## 2. Struktur Dokumen PRD Modular (Suite 00–14)

Sistem didokumentasikan secara modular agar setiap agen AI dan software engineer dapat mengimplementasikan satu modul secara fokus tanpa kehilangan konteks global:

| No | File Dokumen | Judul Modul | Cakupan Utama |
|---|---|---|---|
| **00** | `00-overview.md` | **Overview & Foundation** | Glosarium, peta modular, stakeholder, konvensi ID kebutuhan. |
| **01** | `01-arsitektur.md` | **Sistem & Arsitektur Data** | Topologi servis, diagram Mermaid, alur antrean Redis/Celery, toleransi kesalahan. |
| **02** | `02-database.md` | **Skema & Desain Database** | ER diagram, DDL PostgreSQL lengkap, indexing, partisi time-series, retensi data. |
| **03** | `03-auth-role.md` | **Autentikasi & Hak Akses** | Auth session/JWT, Role RBAC, manajemen API Keys, keamanan kredensial. |
| **04** | `04-scraper-core.md` | **Scraper Engine & Pipeline** | Base adapter interface, pipeline Fetch-Parse-Validate-Normalize, deteksi anomali. |
| **05** | `05-adapter-ecommerce.md` | **Spesifikasi Adapter Platform** | Detail adapter Tokopedia, Shopee, mitigasi bot, serta integrasi data pangan PIHPS/BPS. |
| **06** | `06-produk-pantauan.md` | **Watch Items Management** | CRUD produk pantauan, input via URL/keyword, validasi domain, limit kuota. |
| **07** | `07-hasil-riwayat.md` | **Hasil & Agregasi Riwayat** | Penyajian tabel harga, filter multi-dimensi, grafik tren, time-series aggregation. |
| **08** | `08-import-export.md` | **Data Import & Export** | Generator CSV/XLSX flat file, background export job, template import bulk SKU. |
| **09** | `09-api.md` | **RESTful API & Integrasi ERP** | Kontrak API v1, authentication header, response envelope, paginasi cursor, Swagger/OpenAPI. |
| **10** | `10-monitoring.md` | **Monitoring, Log & Alerting** | Job health metrics, audit trail, structured JSON logging, Telegram/Email alert. |
| **11** | `11-admin.md` | **Admin Control Panel** | Manajemen user, konfigurasi marketplace, override kuota, inspeksi snapshot. |
| **12** | `12-ui-ux.md` | **UI/UX & Tampilan Visual** | Text wireframes, hierarki halaman, state visual (loading, empty, error), indikator kesegaran data. |
| **13** | `13-tes-qa.md` | **QA, Testing & Fixtures** | Unit test parser dengan HTML fixtures, integration test, Playwright regression suite. |
| **14** | `14-deployment.md` | **Deployment & Release Plan** | Topologi VPS Ubuntu 22.04 + aaPanel, Docker service, systemd units, backup & rollback. |

Dokumen pelengkap:
- `konsep.md`: Visi bisnis, target user, dan kelayakan komersial.
- `rules.md` (dan `CLAUDE.md`): Pedoman operasional AI Coding Agent saat mengeksekusi kode.
- `roadmap.md`: Jadwal rilis 4 fase implementasi dari PoC hingga Enterprise Scale.

---

## 3. Konvensi Penulisan dan Identifikasi Kebutuhan

Setiap kebutuhan fungsional dan teknis di seluruh PRD menggunakan format ID unik dengan pola:
`FR-[MODUL]-[NOMOR]` untuk Kebutuhan Fungsional (Functional Requirement)
`NFR-[MODUL]-[NOMOR]` untuk Kebutuhan Non-Fungsional (Non-Functional Requirement)

Contoh:
- `FR-SCR-001`: Scraper Core harus mengekstrak harga dalam format angka bersih IDR.
- `FR-API-004`: Endpoint `/api/v1/results` harus mendukung filter tanggal `date_from` dan `date_to`.
- `NFR-SEC-002`: Seluruh API Key wajib di-hash menggunakan SHA-256 sebelum disimpan ke basis data.

### Penanda Ketidakpastian
- `[ASUMSI]`: Keputusan teknis atau bisnis yang diambil berdasarkan praktik terbaik namun belum diverifikasi secara formal dengan klien.
- `[PERLU DIVERIFIKASI]`: Elemen teknis (misal class selector CSS, batas limit e-commerce) yang wajib diuji langsung terhadap target live sebelum difinalisasi ke kode produksi.

---

## 4. Stakeholder & Peran Proyek

| Nama / Entitas | Peran | Tanggung Jawab Utama |
|---|---|---|
| **Arkin (JalaninWeb)** | Project Owner & Lead Architect | Menentukan arah produk, infrastruktur server, dan delivery akhir. |
| **AI Coding Agent** | Autonomous Core Developer | Mengimplementasikan kode backend/frontend sesuai spesifikasi PRD modular. |
| **Tim Procurement Jalanin Web** | Lead Customer & Feedback Provider | Menentukan daftar SKU kritis (minyak, telur, dsb.) dan memverifikasi kegunaan output data. |
| **Tim IT Jalanin Web** | ERP Integration Partner | Menentukan skema konsumsi API JSON untuk ditarik ke sistem gudang/ERP internal mereka. |

---

## 5. Pertanyaan Terbuka Dokumen 00
- [ ] Format serialisasi apa yang paling disukai tim IT Jalanin Web untuk data tanggal di API (ISO-8601 UTC vs Epoch Timestamp)? *(Standar APS: ISO-8601 UTC)*.
- [ ] Apakah Jalanin Web membutuhkan kustomisasi nama field JSON agar identik 100% dengan database ERP mereka? *(Standar APS: Menyediakan skema canonical standar v1)*.
