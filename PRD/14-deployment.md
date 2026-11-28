# PRD 14: Topologi Deployment, Infrastruktur VPS & Rencana Rilis

**Kode Dokumen:** APS-PRD-14  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Lead Infrastructure & DevOps Engineer

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan arsitektur infrastruktur server, spesifikasi lingkungan, prosedur deployment, strategi pencadangan data (*backup*), serta rencana rilis 4 fase untuk sistem APS. Mengakomodasi keahlian pendiri (JalaninWeb) di bidang rekayasa jaringan dan preferensi stack yang efisien, sistem dirancang untuk dapat beroperasi dengan stabilitas tinggi pada single-node **VPS Linux Ubuntu 22.04 LTS** yang dikelola melalui **aaPanel** dan systemd daemon.

---

## 1. Spesifikasi Server & Kebutuhan Resource

### 1.1 Kebutuhan Minimum (Lingkungan PoC / Produksi Awal)
- **Sistem Operasi:** Ubuntu 22.04 LTS (Jammy Jellyfish) 64-bit.
- **CPU:** 2 vCPU Core.
- **RAM:** 4 GB RAM (Disarankan 8 GB jika menjalankan > 3 instance browser Playwright secara simultan).
- **Penyimpanan:** 40 GB NVMe / SSD Storage.
- **Jaringan:** 1 Dedicated Public IPv4 dengan bandwidth minimal 100 Mbps unmetered.
- **Panel Manajemen:** aaPanel versi stabil (untuk Nginx, Database, SSL Let's Encrypt).

### 1.2 Dependensi Sistem Operasi (Headless Chromium)
Server wajib dipasangi paket dependensi Linux untuk headless browser Playwright:
```bash
sudo apt-get update && sudo apt-get install -y \
    libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
    libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 \
    libxrandr2 libgbm1 libasound2 libpango-1.0-0 libcairo2
```

---

## 2. Topologi Layanan Server (Single Node VPS)

```
                    Internet (HTTPS / Port 443)
                                 │
                                 ▼
                     [Nginx Reverse Proxy / SSL]
                                 │
                ┌────────────────┴────────────────┐
                ▼                                 ▼
    [Web Dashboard / API Service]      [Static Assets / Snapshots]
    (Port 8000 / PHP-FPM / Uvicorn)
                │
                ├─────────────────────────────────┐
                ▼                                 ▼
       [PostgreSQL 16 DB]                  [Redis 7 Broker]
         (Port 5432)                         (Port 6379)
                ▲                                 │
                │                                 ▼
                │                      [aps-scraper-worker.service]
                │                      (Playwright / Python Celery)
                │                                 ▲
                └─────────────────────────────────┤
                                                  │
                                       [aps-beat-scheduler.service]
                                       (Cron Pemicu Subuh 06:00 WIB)
```

---

## 3. Konfigurasi Systemd Daemons

Dua service latar belakang dijalankan secara otomatis oleh systemd:

### 3.1 Worker Service (`/etc/systemd/system/aps-worker.service`)
```ini
[Unit]
Description=APS Scraper Celery Worker Daemon
After=network.target redis-server.service postgresql.service

[Service]
Type=simple
User=www
WorkingDirectory=/www/wwwroot/aps.jalaninweb.com/scraper
ExecStart=/www/wwwroot/aps.jalaninweb.com/.venv/bin/celery -A aps.scraper.worker worker --loglevel=INFO -c 2
Restart=always
RestartSec=10
EnvironmentFile=/www/wwwroot/aps.jalaninweb.com/.env

[Install]
WantedBy=multi-user.target
```

### 3.2 Scheduler Service (`/etc/systemd/system/aps-beat.service`)
```ini
[Unit]
Description=APS Periodic Beat Scheduler Daemon
After=network.target redis-server.service

[Service]
Type=simple
User=www
WorkingDirectory=/www/wwwroot/aps.jalaninweb.com/scraper
ExecStart=/www/wwwroot/aps.jalaninweb.com/.venv/bin/celery -A aps.scraper.worker beat --loglevel=INFO
Restart=always
RestartSec=10
EnvironmentFile=/www/wwwroot/aps.jalaninweb.com/.env

[Install]
WantedBy=multi-user.target
```

---

## 4. Strategi Pencadangan (Backup Strategy)

1. **Backup Basis Data PostgreSQL Harian:**
   - Skrip cron mengeksekusi `pg_dump` otomatis setiap pukul 02:00 WIB:
     ```bash
     pg_dump -U aps_user aps_db | gzip > /backup/aps_db_$(date +\%Y\%m\%d).sql.gz
     ```
   - Retensi lokal dipertahankan selama 7 hari terakhir.
2. **Pencadangan Konfigurasi & Kode:**
   - Seluruh kode aplikasi dan migrasi database tersimpan aman di repositori privat Git.

---

## 5. Rencana Peluncuran 4 Fase (Rollout Plan)

| Fase | Durasi | Target Capaian (Deliverables) |
|---|:---:|---|
| **Fase 1: Foundation (Minggu 1)** | 5 Hari Kerja | - Setup struktur folder & database PostgreSQL.<br/>- Modul Autentikasi dasar (M03).<br/>- Scraper Core & Adapter Tokopedia PoC (M04, M05).<br/>- Unit test parser Tokopedia dengan file fixtures nyata. |
| **Fase 2: Core Features (Minggu 2)** | 5 Hari Kerja | - CRUD Watch Items (M06).<br/>- Integrasi antrean scheduler Redis subuh.<br/>- Penyajian tabel hasil scraping & ekspor CSV (M07, M08).<br/>- Endpoint REST API dasar untuk konsumsi ERP (M09).<br/>- **Penyelesaian Milestone PoC Jalanin Web**. |
| **Fase 3: Expansion & Polish (Minggu 3-4)** | 10 Hari Kerja | - Integrasi Adapter Shopee & Sumber Acuan PIHPS.<br/>- Monitoring Telegram bot & alert email otomatis (M10).<br/>- Polish antarmuka web dashboard responsif (M12).<br/>- Deployment ke VPS produksi aaPanel. |
| **Fase 4: Enterprise Scale (Bulan 2+)** | Berkelanjutan | - Visualisasi grafik tren historis 90 hari.<br/>- Impor masal Excel & matching produk berbantu AI.<br/>- Push webhook otomatis ke server ERP Jalanin Web. |

---

## 6. Prosedur Rollback Cepat (Quick Rollback Procedure)

Jika versi baru yang di-deploy mengalami kegagalan ekstraksi kritis di lingkungan produksi:
1. Kembalikan kode aplikasi ke tag Git sebelumnya: `git checkout tags/v1.0.X`.
2. Jalankan migrasi rollback jika ada perubahan skema database.
3. Restart seluruh daemon service dalam 1 baris perintah:
   ```bash
   sudo systemctl restart aps-worker aps-beat && sudo systemctl reload nginx
   ```
4. Verifikasi status operasional via healthcheck endpoint: `curl https://aps.jalaninweb.com/api/v1/health`.

---

## 7. Pertanyaan Terbuka Dokumen 14
- [x] **Panel VPS:** Dikonfirmasi menggunakan aaPanel pada VPS Ubuntu 22.04 LTS untuk kemudahan pengelolaan Nginx vhost, SSL otomatis, dan isolasi direktori `/www/wwwroot`.
- [ ] Apakah Jalanin Web memerlukan koneksi private VPN (misal WireGuard / IPsec) antara server APS dan server ERP internal mereka? *(Standar PoC: Melalui HTTPS publik aman dengan API Key)*.
