# PRD 12: Spesifikasi Desain Antarmuka Pengguna & Wireframes (UI/UX)

**Kode Dokumen:** APS-PRD-12  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Lead UI/UX & Frontend Designer

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan filosofi desain visual, tata letak (*wireframes*), dan alur interaksi pengguna untuk web dashboard **APS**. Antarmuka dirancang dengan pendekatan *anti-slop* berstandar enterprise: mengutamakan densitas data yang efisien, kontras visual yang jelas, navigasi keyboard yang bersahabat, bebas dari elemen dekoratif berlebihan, serta responsif sempurna pada layar mobile (360px), tablet (768px), dan desktop korporat (1280px+).

---

## 1. Prinsip Desain & Tema Visual

- **Palet Warna Korporat Bersih:**
  - Latar Belakang: Neutral Slate 50 (`#f8fafc`) dengan kartu konten putih murni (`#ffffff`).
  - Warna Aksen Utama: Deep Navy Blue (`#0f172a` & `#1e3a8a`) memancarkan kredibilitas B2B dan stabilitas sistem.
  - Warna Aksen Aksi: Emerald Green (`#059669`) untuk tombol sukses/tambah dan status online.
  - Warna Peringatan & Bahaya: Amber (`#d97706`) untuk anomali harga; Rose Red (`#e11d48`) untuk kegagalan scraper.
- **Tipografi:** Sans-serif modern berorientasi teknis (*Inter* atau *Plus Jakarta Sans*) dengan font monospace (*JetBrains Mono* / *Roboto Mono*) khusus untuk angka harga, mata uang IDR, dan token API Key.
- **Kontras WCAG AA:** Rasio kontras teks minimal 4.5:1 untuk menjamin keterbacaan di lingkungan pencahayaan kantor.

---

## 2. Struktur Navigasi Aplikasi

```
APS Web App
├── /login                       <- Autentikasi Pengguna
├── /dashboard                   <- Ringkasan Metrik & Status Cepat
├── /watch-items                 <- Manajemen Produk Pantauan (CRUD)
├── /results                     <- Tabel Data Hasil Scraping & Detail
├── /analytics                   <- Grafik Tren Historis (Fase 2)
├── /exports                     <- Generator Laporan CSV / Excel
├── /api-keys                    <- Manajemen Token Integrasi ERP
└── /admin                       <- Panel Administrator (Khusus Admin)
    ├── /admin/users
    ├── /admin/marketplaces
    └── /admin/audit-logs
```

---

## 3. Wireframes Teks (Layout Deskriptif & Komponen Utama)

### 3.1 Halaman Dashboard Utama (`/dashboard`)
```text
+-----------------------------------------------------------------------------------+
|  [APS Logo]  Produk Pantauan   Hasil Scraping   Ekspor Data   API Keys   [Akun: Jalanin Web v] |
+-----------------------------------------------------------------------------------+
|  RINGKASAN MONITORING HARGA                             [ + Tambah Produk Pantauan ]|
|                                                                                   |
|  +--------------------+  +--------------------+  +--------------------+           |
|  | TOTAL PRODUK AKTIF |  | RATA-RATA UPDATE   |  | DETEKSI ANOMALI    |           |
|  | 18 / 20 SKU        |  | 95% Hari Ini       |  | 1 Perlu Review     |           |
|  | (90% Kuota)        |  | Pukul 06:05 WIB    |  | Minyak Goreng 2L   |           |
|  +--------------------+  +--------------------+  +--------------------+           |
|                                                                                   |
|  PRODUK DENGAN PERGERAKAN HARGA TERAKHIR                                          |
|  +-----------------------------------------------------------------------------+  |
|  | Produk              | Marketplace | Harga Terbaru  | Perubahan  | Diambil   |  |
|  |---------------------|-------------|----------------|------------|-----------|  |
|  | Minyak Bimoli 2L    | Tokopedia   | Rp 34.500      | +Rp 500 ^  | 6 jam lalu|  |
|  | Telur Ayam 1kg      | Tokopedia   | Rp 28.000      | -Rp 1.000 v| 6 jam lalu|  |
|  | Gula Pasir 1kg      | Shopee      | Rp 17.500      | Tetap =    | 6 jam lalu|  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
```

### 3.2 Halaman Hasil Scraping (`/results`)
```text
+-----------------------------------------------------------------------------------+
|  DATA HARGA TERBARU                                       [ Export CSV ] [ XLSX ] |
|  Filter: [Semua Marketplace v] [Status: Normal v] Cari: [ Ketik nama...        ]  |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | [x] Produk & Toko         | Harga Listing  | Normalisasi   | Update  | Aksi |  |
|  |---------------------------|----------------|---------------|---------|------|  |
|  | [x] Bimoli Pouch 2 Liter  | Rp 34.500      | Rp 17.250 / L | [Hijau] | Detail| |
|  |     Toko: Official Store  | (Diskon 9%)    | Basis: 2.00 L | 6j lalu | Run  |  |
|  |---------------------------|----------------|---------------|---------|------|  |
|  | [x] Beras Ramos 5 Kg      | Rp 72.000      | Rp 14.400 / Kg| [Hijau] | Detail| |
|  |     Toko: Jaya Makmur     | (Harga Normal) | Basis: 5.00 Kg| 6j lalu | Run  |  |
|  +-----------------------------------------------------------------------------+  |
|  Menampilkan 1-10 dari 18 produk                     Halaman: [ < ] 1 [ 2 ] [ > ] |
+-----------------------------------------------------------------------------------+
```

---

## 4. Aturan Tampilan Kesegaran Data (Data Freshness Rules)

Keberhasilan interpretasi data sangat bergantung pada kejelasan waktu pengambilan:
- **Status Segar (Fresh - Hijau):** Data diambil `< 24 jam` yang lalu. Ditandai dengan badge hijau: `● Diambil 4 jam lalu`.
- **Status Menunggu (Aging - Kuning):** Data berumur `24 – 48 jam`. Ditandai dengan badge kuning: `▲ Diambil 28 jam lalu`.
- **Status Usang (Stale - Merah):** Data berumur `> 48 jam` (indikasi job gagal atau dinonaktifkan). Ditandai dengan badge merah: `■ Data Usang (3 hari lalu)`.

---

## 5. Skenario Pengujian UI/UX
- **TC-UI-01:** Verifikasi antarmuka tabel data dapat digulir secara horizontal pada layar ponsel pintar (360px) tanpa merusak layout sidebar.
- **TC-UI-02:** Verifikasi seluruh aksi interaktif (buka modal, submit form) memiliki indikator visual loading (*spinner / disabled state*) untuk mencegah multiple submission.

---

## 6. Pertanyaan Terbuka Dokumen 12
- [ ] Apakah Jalanin Web menyukai tema antarmuka terang (*Light Mode*) secara permanen atau membutuhkan toggle *Dark Mode*? *(Standar PoC: Light Mode korporat bersih)*.
