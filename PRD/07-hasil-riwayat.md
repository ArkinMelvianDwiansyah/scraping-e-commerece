# PRD 07: Modul Hasil Scraping & Analisis Riwayat Harga

**Kode Dokumen:** APS-PRD-07  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Data & Analytics Architect

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan fungsionalitas penyajian **Hasil Scraping & Analisis Riwayat Harga (Price History)**. Modul ini mengubah rekaman data mentah menjadi wawasan bisnis (*business intelligence*) yang dapat langsung dimanfaatkan oleh tim procurement dan finance Jalanin Web. Fitur mencakup tabel harga terbaru interaktif, indikator kesegaran data (*freshness indicator*), deteksi anomali, kalkulasi harga per satuan basis (unit price), serta grafik tren pergerakan harga komoditas.

---

## 1. User Stories

- **US-RES-01:** *Sebagai Staf Procurement*, saya ingin melihat tabel ringkasan harga terbaru dari seluruh produk yang dipantau hari ini, agar saya langsung mengetahui harga terendah di pasar sebelum melakukan pembelian.
- **US-RES-02:** *Sebagai Manajer Finance*, saya ingin melihat grafik riwayat pergerakan harga 30 hari terakhir per produk, agar saya memahami tren inflasi dan pola musiman harga bahan pokok.
- **US-RES-03:** *Sebagai Staf Procurement*, saya ingin melihat harga normalisasi per liter/kg, agar saya bisa membandingkan kemasan 2L vs 5L secara adil (*apple-to-apple*).
- **US-RES-04:** *Sebagai Auditor Internal*, saya ingin melihat snapshot waktu pengambilan dan link toko asal untuk setiap data harga, agar data dapat dipertanggungjawabkan keabsahannya.
- **US-RES-05:** *Sebagai Pengguna*, saya ingin memfilter tabel berdasarkan platform marketplace (Tokopedia, Shopee, PIHPS) dan rentang tanggal tertentu, agar saya dapat fokus pada segmen yang relevan.

---

## 2. Kriteria Penerimaan (Acceptance Criteria - Gherkin)

```gherkin
Scenario: Penyajian Tabel Hasil Harga Terbaru
  Given pengguna membuka menu "/results"
  Then sistem menampilkan tabel yang memuat data hasil scraping paling akhir per Watch Item aktif
  And setiap baris memuat: Nama Produk, Toko, Harga Saat Ini, Harga Normalisasi (Per Satuan), Waktu Diperbarui, dan Status
  And jika data diambil < 24 jam yang lalu, badge waktu berwarna hijau ("6 jam lalu")
  And jika data diambil > 48 jam yang lalu, badge waktu berwarna merah peringatan ("2 hari lalu - Usang")

Scenario: Deteksi Anomali Ditampilkan Secara Jelas
  Given sebuah produk memiliki flag "is_anomalous = TRUE" karena lonjakan harga 60%
  When baris produk ditampilkan di tabel
  Then sistem menampilkan ikon peringatan kuning bersimbol "Periksa Anomali"
  And saat di-hover, tooltip menampilkan: "Harga melonjak 60% dibanding rata-rata 7 hari (Rp 22.000 -> Rp 35.200)"
```

---

## 3. Komputasi & Metrik Analitik

1. **Harga Normalisasi Satuan (Normalized Unit Price):**
   - Formula: `Unit Price = price_current / unit_quantity`
   - Contoh: Produk "Minyak Goreng 2 Liter" harga Rp 34.000 -> Satuan acuan 2L -> `Normalized Price = Rp 17.000 / Liter`.
2. **Statistik Rangkuman 30 Hari:**
   - **Harga Terendah (Min Price):** Titik harga paling murah yang pernah tercatat dalam 30 hari.
   - **Harga Tertinggi (Max Price):** Titik harga puncak dalam 30 hari.
   - **Rata-rata Bergerak 7 Hari (7-Day Moving Average):** Acuan stabilitas harga pasar terkini.

---

## 4. Spesifikasi Visualisasi Grafik Tren (Fase 2)

- **Tipe Visualisasi:** Multi-series Line Chart interaktif (menggunakan Chart.js atau ApexCharts).
- **Sumbu X:** Linimasa Waktu (Harian, format DD/MM/YYYY).
- **Sumbu Y:** Nilai Harga dalam Rupiah (Rp).
- **Fitur Interaktif:**
  - Toggle rentang waktu: [7 Hari] [30 Hari] [90 Hari] [Semua].
  - Garis pembanding: Garis harga listing e-commerce dapat ditumpuk dengan garis data acuan nasional (PIHPS) untuk melihat deviasi harga pasar bebas vs harga pangan resmi pemerintah.

---

## 5. Antarmuka API Hasil & Riwayat

### `GET /api/v1/watch-items/{id}/prices`
Mengembalikan harga terbaru dan riwayat pergerakan harga untuk 1 produk.

#### Contoh Respon JSON
```json
{
  "status": "success",
  "data": {
    "watch_item_id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "label": "Minyak Goreng Bimoli 2L",
    "marketplace": "Tokopedia",
    "current_price": {
      "price": 34500.00,
      "original_price": 38000.00,
      "discount_pct": 9.21,
      "unit_price": 17250.00,
      "unit_label": "Rp 17.250 / LITER",
      "store_name": "Bimoli Official Store",
      "stock_status": "IN_STOCK",
      "scraped_at": "2026-11-20T06:04:12Z"
    },
    "statistics_30d": {
      "min_price": 33000.00,
      "max_price": 36000.00,
      "avg_price": 34200.00
    },
    "history": [
      { "date": "2026-11-18", "price": 34000.00 },
      { "date": "2026-11-19", "price": 34000.00 },
      { "date": "2026-11-20", "price": 34500.00 }
    ]
  }
}
```

---

## 6. Skenario Pengujian (QA Test Cases)
- **TC-RES-01:** Verifikasi perhitungan harga normalisasi per liter menghasilkan pembagian matematis yang tepat hingga 2 digit desimal.
- **TC-RES-02:** Verifikasi filter rentang tanggal hanya menampilkan data riwayat yang berada dalam rentang inklusif `date_from` dan `date_to`.
- **TC-RES-03:** Verifikasi penanganan produk baru yang belum memiliki riwayat: tabel menampilkan label "Belum ada riwayat" tanpa memicu exception null pointer.

---

## 7. Pertanyaan Terbuka Dokumen 07
- [ ] Apakah Jalanin Web membutuhkan notifikasi threshold harga (misal alert saat harga minyak turun di bawah Rp 32.000/2L)? *(Catatan: Masuk roadmap Fase 2)*.
