# PRD 01: Arsitektur Sistem & Data Pipeline

**Kode Dokumen:** APS-PRD-01  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Software Architect

---

## Ringkasan Eksekutif
Dokumen ini menetapkan cetak biru arsitektur teknologi platform **APS (Automated Price Scraping)**. Sistem mengadopsi pola arsitektur **Decoupled Asynchronous Worker Architecture**, di mana modul antarmuka pengguna/API sepenuhnya terpisah dari mesin scraping (*Scraper Core*). Keduanya berkomunikasi murni melalui basis data PostgreSQL dan antrean pesan Redis, menjamin sistem tetap responsif, tahan terhadap crash pada browser crawler, dan dapat diskalakan secara horizontal.

---

## 1. Diagram Komponen Sistem (High-Level Architecture)

```mermaid
flowchart TD
    subgraph Klien_Eksternal["Klien & Pengguna"]
        U_Web["Browser Pengguna (Admin / Jalanin Web)"]
        U_ERP["Sistem ERP Jalanin Web (API Client)"]
    end

    subgraph Presentation_Layer["Presentation & API Layer (Web Server)"]
        Nginx["Nginx Reverse Proxy & SSL (Port 80/443)"]
        Web_App["Web Application Backend (Laravel 11 / FastAPI)"]
        REST_API["RESTful JSON API Engine"]
    end

    subgraph Coordination_Layer["Coordination & Queue Layer"]
        Redis_Broker[("Redis Broker & Celery Queue")]
        Cron_Scheduler["APS Beat Scheduler (Periodic Trigger)"]
    end

    subgraph Execution_Layer["Scraper Worker Cluster (Python Runtime)"]
        Worker_1["Scraper Worker 1 (Playwright Chromium)"]
        Worker_2["Scraper Worker 2 (Lightweight HTTPX)"]
        Base_Engine["APS Core Pipeline (Fetch -> Parse -> Validate)"]
        Adapter_Tokped["Tokopedia Adapter"]
        Adapter_Shopee["Shopee Adapter"]
        Adapter_PIHPS["PIHPS / Cadangan Pangan"]
    end

    subgraph Data_Layer["Storage & Persistence Layer"]
        Postgres_DB[("PostgreSQL 16 Enterprise DB\n(Users, Jobs, Watch Items, Price History)")]
        Disk_Snapshots[("Raw HTML/JSON Disk Storage\n(/var/snapshots/aps)")]
    end

    %% Relasi Alur
    U_Web -->|HTTPS Web UI| Nginx
    U_ERP -->|HTTPS REST API / X-API-Key| Nginx
    Nginx --> Web_App
    Nginx --> REST_API

    Web_App -->|Query & Tampilkan Hasil| Postgres_DB
    REST_API -->|Tarik Data JSON Terkini| Postgres_DB
    Web_App -->|Dispatch Manual Scrape Job| Redis_Broker
    Cron_Scheduler -->|Enqueue Jadwal Rutin Jam 06:00| Redis_Broker

    Redis_Broker -->|Pop Job Message| Worker_1
    Redis_Broker -->|Pop Job Message| Worker_2

    Worker_1 --> Base_Engine
    Worker_2 --> Base_Engine
    Base_Engine --> Adapter_Tokped
    Base_Engine --> Adapter_Shopee
    Base_Engine --> Adapter_PIHPS

    Adapter_Tokped -.->|Scrape Publik| Target_Tokped["Web Tokopedia (Public)"]
    Adapter_Shopee -.->|Scrape Publik| Target_Shopee["Web Shopee (Public)"]
    Adapter_PIHPS -.->|Fetch Data Acuan| Target_PIHPS["Portal Data Pangan Nasional"]

    Base_Engine -->|Tulis Hasil Tervalidasi & Histori| Postgres_DB
    Base_Engine -->|Simpan Snapshot Mentah| Disk_Snapshots
```

---

## 2. Alur Data End-to-End (Data Flow Life Cycle)

Berikut tahapan lengkap pergerakan data dari pendaftaran produk hingga data dikonsumsi ERP:

```mermaid
sequenceDiagram
    autonumber
    actor Admin as User / Tim Jalanin Web
    participant Web as Web Dashboard / API
    participant DB as PostgreSQL DB
    participant Queue as Redis Queue
    participant Worker as Python Scraper Worker
    participant Ecom as Target E-Commerce
    participant ERP as ERP Jalanin Web

    Admin->>Web: Input Watch Item (Contoh: "Minyak Bimoli 2L", Tokopedia)
    Web->>DB: INSERT INTO watch_items (status='ACTIVE', freq='DAILY')
    
    Note over Queue,Worker: Jam 06:00 WIB (Pemicu Terjadwal APS Beat)
    Queue->>Worker: Dispatch Job (watch_item_id, URL/Keyword)
    Worker->>DB: UPDATE scrape_jobs SET status='RUNNING'
    
    Worker->>Ecom: Headless Fetch (Playwright / HTTPX + Stealth)
    Ecom-->>Worker: Kembalikan HTML / JSON Response
    
    Worker->>Worker: 1. Simpan Raw Snapshot ke Disk<br/>2. Parsing Field (Nama, Harga, Toko)<br/>3. Validasi (Cek Harga > 0, Lonjakan < 50%)<br/>4. Normalisasi Satuan (2L -> 2.00 LITER)
    
    alt Data Valid
        Worker->>DB: INSERT INTO scrape_results & price_history
        Worker->>DB: UPDATE scrape_jobs SET status='SUCCESS', duration_ms=4200
    else Data Anomali / Gagal
        Worker->>DB: UPDATE scrape_jobs SET status='FAILED', retry_count=retry_count+1
        Worker->>Queue: Jadwalkan Ulang (Exponential Backoff, Max 3x)
    end
    
    Note over Web,ERP: Konsumsi Data Oleh Klien
    ERP->>Web: GET /api/v1/watch-items/prices (atau /api/v1/results) (Header: X-API-Key)
    Web->>DB: SELECT data harga terbaru & tren
    DB-->>Web: Dataset Terstruktur
    Web-->>ERP: HTTP 200 OK (JSON Payload Standar)
```

---

## 3. Komponen Utama dan Tanggung Jawab

### 3.1 Web & API Gateway Service
- **Teknologi:** PHP 8.3 (Laravel 11) ATAU Python (FastAPI).
- **Tanggung Jawab:**
  - Melayani dashboard UI, login user, manajemen Watch Items.
  - Menangani ekspor data langsung ke file `.csv` dan `.xlsx`.
  - Mengamankan endpoint REST API menggunakan validasi token `X-API-Key`.
  - Mengirimkan pesan trigger pengerjaan manual ke Redis Queue tanpa menunggu proses scraping selesai (non-blocking).

### 3.2 Scraper Core Service
- **Teknologi:** Python 3.12, Playwright, Scrapling, BeautifulSoup4, Arq / Celery.
- **Tanggung Jawab:**
  - Mengambil antrean job dari Redis.
  - Memilih adapter e-commerce yang sesuai berdasarkan metadata job.
  - Menjalankan fetcher (Chromium headless atau HTTPX).
  - Melakukan sanitasi data, validasi ambang batas harga, dan normalisasi ukuran.
  - Menulis hasil akhir langsung ke database PostgreSQL melalui koneksi connection-pool aman.

### 3.3 Message Broker & Queue
- **Teknologi:** Redis 7 (In-Memory).
- **Tanggung Jawab:**
  - Menampung antrean job scraping (`aps_scrape_high_priority`, `aps_scrape_default`).
  - Mengatur mekanisme delayed retry dan rate-limit throttle per domain e-commerce.

### 3.4 Data Persistence
- **Teknologi:** PostgreSQL 16 dengan ekstensi partisi time-series.
- **Tanggung Jawab:**
  - Menyimpan data transaksional, audit log, dan tabel harga historis append-only.
  - Snapshot file mentah (HTML/JSON) disimpan di sistem berkas lokal (`/var/snapshots/aps/YYYY-MM-DD/`) dengan referensi path di database guna menghemat memori DB.

---

## 4. Strategi Antrean, Retry, & Toleransi Kesalahan

| Aspek | Kebijakan Sistem | Penjelasan Teknis |
|---|---|---|
| **Mekanisme Retry** | 3x Percobaan Maksimal | Percobaan ke-1 gagal -> Tunggu 30 detik -> Percobaan ke-2 -> Tunggu 2 menit -> Percobaan ke-3 -> Masuk Dead-Letter Queue (DLQ). |
| **Timeout Execution** | 45 Detik per Halaman | Jika halaman tidak selesai me-render dalam 45 detik, browser instance langsung di-terminate untuk mencegah memory leak. |
| **Idempotensi Job** | Kunci Unik `idempotency_key` pada `scrape_jobs` | Idempotensi ditegakkan di level job queue via kolom `idempotency_key` (`{watch_item_id}_{trigger}_{YYYY-MM-DD}`). Job terjadwal untuk SKU yang sama pada tanggal yang sama diabaikan jika sudah sukses berjalan, sehingga tabel `price_history` tetap murni *append-only* tanpa risiko duplikasi data dan tanpa operasi UPDATE. |
| **Rate Limiter Per Platform** | Throttle 3 – 8 Detik | Antar-request ke domain yang sama (misal Tokopedia) diwajibkan jeda acak (jitter) 3000ms – 8000ms untuk meniru perilaku manusia normal. |

---

## 5. Kebutuhan Non-Fungsional Arsitektur (NFR)

- **NFR-ARS-001 (Ketersediaan):** Web server dan API harus memiliki ketersediaan (uptime) minimal 99.0% selama jam operasional bisnis (06:00 - 20:00 WIB).
- **NFR-ARS-002 (Throughput Scraper):** Cluster worker harus mampu memproses 20 SKU dalam waktu kurang dari 5 menit pada single node VPS.
- **NFR-ARS-003 (Keamanan Komunikasi):** Semua interaksi eksternal (User Web dan ERP API) wajib melewati protokol HTTPS (TLS 1.3).
- **NFR-ARS-004 (Isolasi Crash):** Kegagalan satu worker Playwright (misal browser crash karena out of memory) tidak boleh mematikan worker lain atau web server utama.

---

## 6. Pertanyaan Terbuka Dokumen 01
- [ ] Apakah pada fase PoC cukup menggunakan 1 antrean Redis tunggal atau memisahkan antrean *Scheduled* vs *User-Triggered*? *(Rekomendasi: 2 antrean terpisah dengan prioritas lebih tinggi untuk User-Triggered)*.
- [ ] Apakah penyimpanan file mentah snapshot di disk lokal VPS membutuhkan kompresi gzip harian? *(Rekomendasi: Ya, aktifkan auto-gzip untuk file berumur >24 jam)*.
