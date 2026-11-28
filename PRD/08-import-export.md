# PRD 08: Modul Ekspor Data & Impor Masal (Import / Export)

**Kode Dokumen:** APS-PRD-08  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Integration Engineer

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan spesifikasi fitur **Ekspor Data (Export Engine)** dan **Impor Masal (Bulk Import)**. Fitur ekspor dirancang untuk memberikan cadangan data (*fail-safe backup*) bagi tim procurement Jalanin Web dalam format CSV dan Excel (XLSX) yang siap dimasukkan ke lembar kerja finansial atau di-upload manual ke sistem internal. Fitur impor masal memungkinkan pendaftaran puluhan SKU produk sekaligus melalui template spreadsheet standar.

---

## 1. User Stories

- **US-EXP-01:** *Sebagai Staf Finance Jalanin Web*, saya ingin mengunduh laporan rekap harga bulanan dalam format CSV/Excel dengan satu klik, agar saya bisa melakukan analisis biaya dan audit pengadaan.
- **US-EXP-02:** *Sebagai Staf Procurement*, saya ingin memfilter data terlebih dahulu (misal: hanya Tokopedia dan hanya bulan November) sebelum menekan tombol ekspor, agar file yang terunduh rapi dan relevan.
- **US-IMP-01:** *Sebagai Admin Procurement*, saya ingin mengimpor daftar 50 link produk bahan pokok menggunakan file template Excel, agar saya tidak perlu menginput satu per satu secara manual melalui web form.
- **US-IMP-02:** *Sebagai Admin Procurement*, saya ingin sistem memvalidasi file impor sebelum disimpan (*dry-run validation*), agar jika ada baris URL yang rusak atau salah format, sistem memberikan laporan baris yang keliru.

---

## 2. Kriteria Penerimaan (Acceptance Criteria - Gherkin)

### 2.1 Ekspor Data ke CSV / Excel (PoC)
```gherkin
Scenario: Ekspor Data Sukses dari Dashboard
  Given pengguna berada di halaman Hasil Scraping
  When pengguna memilih filter tanggal "01/11/2026 - 20/11/2026"
  And pengguna menekan tombol "Export CSV"
  Then sistem menghasilkan file CSV dengan header UTF-8 BOM (agar aksen dan format rupiah terbaca sempurna di Microsoft Excel)
  And nama file mengikuti konvensi: "APS_Export_All_20261120_1830.csv"
  And browser langsung mengunduh file secara streaming tanpa time-out
```

### 2.2 Impor Masal Produk Pantauan (Fase 2)
```gherkin
Scenario: Upload File Impor dengan Validasi Parsial
  Given pengguna mengunggah file "Daftar_SKU_JalaninWeb.xlsx" berisi 15 baris data
  When sistem memproses validasi baris demi baris:
    - 13 baris memiliki format URL Tokopedia yang valid
    - 2 baris memiliki format link mati / domain di luar Tokopedia & Shopee
  Then sistem menampilkan modal pratinjau (preview):
    - "13 produk valid siap diimpor"
    - "2 produk tidak valid (Baris 7: Domain tidak didukung, Baris 12: URL kosong)"
  And pengguna diberikan opsi "Lanjutkan Impor 13 Produk Valid Saja"
```

---

## 3. Format & Skema Kolom Ekspor (CSV / Excel)

File ekspor memuat kolom-kolom standar berikut:

| No | Nama Kolom Header | Tipe Data | Contoh Nilai |
|:---:|---|---|---|
| 1 | `watch_item_label` | String | Minyak Goreng Bimoli 2L |
| 2 | `marketplace` | String | Tokopedia |
| 3 | `product_name` | String | Minyak Goreng Bimoli Pouch 2 Liter - Official |
| 4 | `brand` | String | Bimoli |
| 5 | `price_current` | Numerik (IDR) | 34500 |
| 6 | `price_original` | Numerik (IDR) | 38000 |
| 7 | `discount_pct` | Numerik | 9.21 |
| 8 | `unit_quantity` | Numerik | 2.00 |
| 9 | `unit_category` | String | LITER |
| 10 | `normalized_unit_price`| Numerik (IDR) | 17250 |
| 11 | `store_name` | String | Bimoli Official Store |
| 12 | `store_location` | String | Jakarta Barat |
| 13 | `stock_status` | String | IN_STOCK |
| 14 | `product_url` | String (URL) | https://www.tokopedia.com/... |
| 15 | `scraped_at_wib` | String Waktu | 2026-11-20 13:04:12 |
| 16 | `is_anomalous` | Boolean (0/1)| 0 |

---

## 4. Spesifikasi Teknis Ekspor Streaming

- **NFR-EXP-001 (Streaming Generator):** Ekspor data wajib menggunakan stream generator (`StreamingResponseBody` di FastAPI atau `response()->stream()` di Laravel). Data diambil secara chunk (misal 500 baris per batch) untuk mencegah pemborosan RAM server saat mengekspor ribuan baris data.
- **NFR-EXP-002 (Batas Baris):** Batas maksimal satu kali penarikan file ekspor adalah 50.000 baris data per request.
- **NFR-EXP-003 (Encoding):** File CSV wajib menyertakan karakter BOM (`ï»¿`) di awal file agar teks terbuka secara rapi pada Microsoft Excel di komputer Windows klien.

---

## 5. Skenario Pengujian (QA Test Cases)
- **TC-EXP-01:** Verifikasi file CSV hasil download dapat dibuka di Microsoft Excel tanpa karakter rusak (*garbled text*).
- **TC-EXP-02:** Verifikasi filter marketplace "Tokopedia" menghasilkan CSV yang 100% barisnya hanya berisi marketplace Tokopedia.
- **TC-IMP-01:** Verifikasi template file impor kosong dapat diunduh dari dashboard pengguna.

---

## 6. Pertanyaan Terbuka Dokumen 08
- [ ] Apakah Jalanin Web membutuhkan pengiriman file ekspor terjadwal otomatis via email setiap Senin pagi? *(Rekomendasi: Tambahkan fitur Scheduled Report Email di Fase 2)*.
