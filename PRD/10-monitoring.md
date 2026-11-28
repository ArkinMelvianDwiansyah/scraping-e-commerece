# PRD 10: Sistem Monitoring, Logging & Notifikasi Alert

**Kode Dokumen:** APS-PRD-10  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Lead Site Reliability Engineer (SRE)

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan pilar keandalan sistem (**Observability & SRE**) untuk platform APS. Mengingat situs e-commerce dapat sewaktu-waktu memperbarui struktur HTML atau menerapkan pembatasan akses baru, sistem monitoring proaktif dirancang untuk mendeteksi kegagalan scraping secara *real-time*. Modul ini mencakup metrik keberhasilan job, audit structured logging, serta sistem notifikasi otomatis ke tim engineering sebelum klien menyadari adanya kendala data.

---

## 1. User Stories

- **US-MON-01:** *Sebagai Lead Engineer (Arkin)*, saya ingin menerima notifikasi instan via Telegram/Email ketika sebuah adapter e-commerce mengalami kegagalan berturut-turut, agar saya dapat segera mengupdate selector parser sebelum klien komplain.
- **US-MON-02:** *Sebagai Admin Sistem*, saya ingin melihat dashboard metriks kesehatan job scraping (Success Rate %, rata-rata durasi, jumlah job gagal), agar saya bisa memantau kondisi operasional harian.
- **US-MON-03:** *Sebagai Manajer Procurement Jalanin Web*, saya ingin menerima email peringatan harian (Tier 1 Warning Alert) jika ada komoditas pangan yang melonjak harganya > 25%, agar tim kami dapat mengambil tindakan mitigasi purchasing.

---

## 2. Metrik Kesehatan Utama yang Dipantau

| Metrik | Ambang Batas Sehat (Green) | Ambang Peringatan (Yellow) | Ambang Bahaya (Red) |
|---|:---:|:---:|:---:|
| **Scrape Success Rate** | ≥ 95% | 85% – 94.9% | < 85% (Kirim Alert Instan) |
| **Rata-rata Durasi Job** | < 10 detik/SKU | 10 – 25 detik/SKU | > 25 detik (Indikasi Bottleneck/Throttling) |
| **Tingkat Anomali Harga** | < 2% dari total SKU | 2% – 5% | > 5% (Indikasi Parsing Salah Field) |
| **Server RAM Utilization**| < 75% | 75% – 88% | > 88% (Risiko Crash Headless Browser) |
| **Redis Queue Latency** | < 5 detik | 5 – 30 detik | > 30 detik (Worker Macet / Overload) |

---

## 3. Format Structured Logging (JSON Logs)

Seluruh log Scraper Core dan API dicatat dalam format JSON terstruktur untuk kemudahan agregasi:

```json
{
  "timestamp": "2026-11-20T06:04:15.123Z",
  "level": "INFO",
  "service": "aps-scraper-worker",
  "worker_id": "worker-node-01",
  "job_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
  "watch_item_id": "e6a1b2c3-d4e5-4f6a-8b9c-0d1e2f3a4b5c",
  "marketplace": "tokopedia",
  "event": "SCRAPE_SUCCESS",
  "duration_ms": 4120,
  "extracted_data": {
    "price_current": 34500,
    "store_name": "Official Store",
    "is_anomalous": false
  },
  "message": "Berhasil mengekstrak data produk dalam 4120ms"
}
```

Jika terjadi error pada parser:
```json
{
  "timestamp": "2026-11-20T06:05:22.450Z",
  "level": "ERROR",
  "service": "aps-scraper-worker",
  "job_id": "c8d9e0f1-a2b3-4c5d-6e7f-8a9b0c1d2e3f",
  "marketplace": "tokopedia",
  "event": "PARSE_SELECTOR_FAILED",
  "error_type": "MissingPriceElement",
  "snapshot_path": "/var/snapshots/aps/2026-11-20/job_c8d9e0f1.html.gz",
  "message": "Selector harga 'lblPDPDetailProductPrice' tidak ditemukan pada halaman target"
}
```

---

## 4. Sistem Alerting & Notifikasi

### 4.1 Kanal Notifikasi
- **Fase PoC:** Bot Telegram Khusus Engineering (`@APS_Sentinel_Bot`) & Notifikasi Email Admin.
- **Fase 2:** WhatsApp Gateway Bisnis untuk laporan eksekutif klien.

### 4.2 Aturan Pemicu Alert (Alert Rules)
1. **Rule 1 - Adapter Breaker:** Jika sebuah marketplace mengalami 3 kali kegagalan scraping berturut-turut pada produk yang berbeda, sistem mengirim alert bahaya:  
   *`🚨 [CRITICAL] Adapter Tokopedia berpotensi rusak! 3 kegagalan berturut-turut pada selektor harga. Periksa snapshot sekarang.`*
2. **Rule 2 - Tiered Price Alerts:**
   - **Tier 1 (Warning Alert > 25%):** Email rekap harian dikirimkan ke tim procurement Jalanin Web jika harga komoditas naik/turun > 25% dari rata-rata 7 hari.
   - **Tier 2 (Critical Anomaly Alert > 50%):** Notifikasi instan via Telegram dikirim ke tim engineering jika selisih harga > 50%, menandai perlunya verifikasi potensi error parser atau trik varian seller.
3. **Rule 3 - Daily Summary:** Setiap pukul 07:00 WIB (setelah batch subuh selesai), sistem mengirimkan ringkasan status eksekusi:  
   *`📊 [APS DAILY REPORT] Total SKU: 20 | Sukses: 19 (95%) | Gagal: 1 | Durasi Total: 2m 14s.`*

---

## 5. Skenario Pengujian (QA Test Cases)
- **TC-MON-01:** Verifikasi simulasi error (mematikan jaringan saat scrape) menghasilkan log level `ERROR` yang terstruktur dan memicu retry otomatis.
- **TC-MON-02:** Verifikasi pesan alert Telegram terkirim dan diterima dalam waktu < 10 detik setelah trigger kegagalan 3x terpenuhi.

---

## 6. Pertanyaan Terbuka Dokumen 10
- [ ] Apakah tim Jalanin Web menginginkan invite ke grup Telegram monitoring atau cukup laporan rekap email mingguan? *(Rekomendasi: Telegram untuk tim teknis JalaninWeb, Email mingguan untuk manajemen Jalanin Web)*.
