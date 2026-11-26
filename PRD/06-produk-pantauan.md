# PRD 06: Modul Manajemen Produk Pantauan (Watch Items)

**Kode Dokumen:** APS-PRD-06  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Product Manager

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan fungsionalitas modul **Produk Pantauan (Watch Items)**. Modul ini merupakan titik sentral operasional pengguna di mana tim procurement mendaftarkan URL produk atau kata kunci komoditas yang ingin diawasi harganya, mengatur jadwal pemantauan, menyetel satuan acuan, serta mengontrol status aktif/nonaktif produk guna mengoptimalkan pemanfaatan kuota.

---

## 1. User Stories

- **US-WI-01:** *Sebagai User Procurement*, saya ingin mendaftarkan produk pantauan baru dengan menempelkan link produk Tokopedia, agar sistem mulai mengambil data harganya secara otomatis setiap hari.
- **US-WI-02:** *Sebagai User Procurement*, saya ingin memberi label deskriptif pada produk (misal: "Bimoli 2L - Toko Grosir Jaya"), agar saya mudah mengenalinya di daftar tabel tanpa harus membuka link aslinya.
- **US-WI-03:** *Sebagai User Procurement*, saya ingin menentukan satuan acuan (misal: 2 Liter), agar sistem dapat menghitung kalkulasi harga per liter secara akurat.
- **US-WI-04:** *Sebagai User Procurement*, saya ingin menonaktifkan sementara pantauan produk yang sedang tidak musim/dibutuhkan, agar tidak memakan kuota pantauan saya.
- **US-WI-05:** *Sebagai User Procurement*, saya ingin menekan tombol "Ambil Sekarang" (Manual Scrape Trigger), agar saya bisa langsung mendapatkan data harga terkini tanpa menunggu jadwal cron subuh.

---

## 2. Kriteria Penerimaan (Acceptance Criteria - Gherkin)

### 2.1 Pendaftaran Produk Baru
```gherkin
Scenario: Menambahkan Produk Pantauan via URL Valid
  Given pengguna memiliki sisa kuota aktif (misal: 5 dari 20 digunakan)
  When pengguna mengisi form tambah produk:
    | Label | Minyak Goreng Filma 2L |
    | Marketplace | Tokopedia |
    | URL | https://www.tokopedia.com/filma-official/filma-minyak-goreng-pouch-2l |
    | Satuan | LITER |
    | Jumlah Satuan | 2.00 |
  And menekan tombol "Simpan Produk"
  Then sistem memvalidasi bahwa URL berasal dari domain Tokopedia
  And sistem membuat record baru di tabel "watch_items" dengan status "is_active = TRUE"
  And sistem otomatis memicu job scraping perdana ke antrean Redis
  And pengguna melihat pesan sukses "Produk berhasil ditambahkan dan antrean scraping dimulai"

Scenario: Menambahkan Produk Melebihi Kuota
  Given pengguna telah menggunakan 20 dari 20 kuota produk
  When pengguna mencoba menambahkan produk baru ke-21
  Then sistem menolak penyimpanan dan menampilkan modal "Batas Kuota Tercapai (20/20). Hubungi administrator untuk penambahan kuota."
```

### 2.2 Trigger Scraping Manual
```gherkin
Scenario: Menjalankan Scraping Manual dengan Debounce Cooldown
  Given produk memiliki jadwal harian dan terakhir diambil 3 jam yang lalu
  When pengguna menekan tombol "Ambil Data Sekarang" pada baris produk
  Then tombol berubah status menjadi loading "Mengambil Data..."
  And job scraping dengan prioritas tinggi dimasukkan ke antrean Redis
  And tombol terkunci (disabled) selama 10 menit (cooldown) untuk mencegah spamming server
```

---

## 3. Validasi & Aturan Bisnis

- **BR-WI-001 (Validasi Domain):** URL yang diinput harus cocok dengan whitelist domain marketplace aktif (`*.tokopedia.com`, `*.shopee.co.id`). URL di luar domain yang didukung langsung ditolak dengan pesan error yang jelas.
- **BR-WI-002 (Batas Kuota Pengguna):** Default batas kuota akun PoC adalah 20 Watch Items aktif. Item yang berstatus `is_active = FALSE` tidak dihitung dalam kuota pemakaian aktif.
- **BR-WI-003 (Pencegahan Duplikasi URL):** Satu pengguna tidak diperbolehkan mendaftarkan URL produk yang sama lebih dari satu kali.
- **BR-WI-004 (Jadwal Default):** Semua produk baru secara default dijadwalkan pada frekuensi `DAILY` yang dieksekusi pada pukul 06:00 WIB.

---

## 4. Antarmuka API Modul Produk Pantauan

| Method | Endpoint Path | Deskripsi Fungsi | Hak Akses |
|---|---|---|---|
| `GET` | `/api/v1/watch-items` | Menampilkan seluruh produk pantauan milik pengguna | User, Admin |
| `POST` | `/api/v1/watch-items` | Mendaftarkan produk pantauan baru | User, Admin |
| `GET` | `/api/v1/watch-items/{id}` | Menampilkan detail 1 produk pantauan | User, Admin |
| `PUT` | `/api/v1/watch-items/{id}` | Mengubah label, satuan, atau status aktif/nonaktif | User, Admin |
| `DELETE` | `/api/v1/watch-items/{id}` | Menghapus produk pantauan beserta riwayatnya | User, Admin |
| `POST` | `/api/v1/watch-items/{id}/run` | Memicu eksekusi scraping manual saat itu juga | User, Admin |

### Contoh Request Payload `POST /api/v1/watch-items`
```json
{
  "marketplace_slug": "tokopedia",
  "label": "Minyak Goreng Sania Pouch 2 Liter",
  "input_type": "URL",
  "keyword_or_url": "https://www.tokopedia.com/sania-official/sania-minyak-goreng-pouch-2-liter",
  "unit_category": "LITER",
  "unit_quantity": 2.00,
  "frequency": "DAILY"
}
```

---

## 5. Kebutuhan Antarmuka Pengguna (UI Requirements)
- Halaman memuat daftar produk berbentuk tabel interaktif yang dilengkapi:
  - Kolom: Label Produk, Marketplace Icon, Harga Terakhir, Tanggal Update, Status (Aktif/Nonaktif), Aksi.
  - Kartu ringkasan kuota di bagian atas: *"Kuota Terpakai: 12 / 20 Produk"*.
  - Modal Form "Tambah Produk Pantauan" dengan fitur preview otomatis logo marketplace saat URL ditempelkan.

---

## 6. Skenario Pengujian (QA Test Cases)
1. Pendaftaran produk dengan format URL salah (contoh: `https://facebook.com/...`) wajib gagal dengan pesan kesalahan validasi.
2. Pengujian penonaktifan produk: Memastikan produk nonaktif tidak dieksekusi saat cron subuh berjalan.
3. Pengujian tombol hapus produk: Menampilkan dialog konfirmasi mitigasi kesalahan hapus (*danger modal*).

---

## 7. Pertanyaan Terbuka Dokumen 06
- [ ] Apakah pengguna membutuhkan fitur tagging / pengelompokan produk (misal tag: `#MinyakGoreng`, `#Telur`, `#Gula`)? *(Catatan: Masuk roadmap Fase 2)*.
