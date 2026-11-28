# PRD 11: Modul Admin Panel & Tata Kelola Sistem

**Kode Dokumen:** APS-PRD-11  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Backend Architect & DevOps

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan fungsionalitas **Admin Control Panel**. Modul ini didedikasikan secara eksklusif bagi administrator teknis (Arkin / tim JalaninWeb) untuk mengawasi seluruh siklus operasional platform APS. Kapabilitas mencakup tata kelola akun pengguna, alokasi batas kuota Watch Items, manajemen status adapter marketplace, inspeksi file snapshot mentah untuk debugging, peninjauan log audit sistem, serta kontrol intervensi antrean job scraping.

---

## 1. User Stories

- **US-ADM-01:** *Sebagai Admin Sistem*, saya ingin melihat daftar seluruh pengguna terdaftar, mengubah status aktif, dan menyetel kuota produk (misal menaikkan kuota Jalanin Web menjadi 50 produk), agar alokasi resource server terkontrol dengan adil.
- **US-ADM-02:** *Sebagai Admin Sistem*, saya ingin mengubah status adapter marketplace (misal menandai Tokopedia sebagai `DEGRADED` atau `DISABLED`) dengan satu klik, agar scheduler tidak membebani server saat sebuah platform sedang menerapkan proteksi ketat.
- **US-ADM-03:** *Sebagai Admin Sistem*, saya ingin menginspeksi snapshot file mentah (HTML/JSON) dari job yang gagal langsung dari dashboard, agar saya dapat mengetahui perubahan elemen CSS tanpa perlu login SSH ke server VPS.
- **US-ADM-04:** *Sebagai Admin Sistem*, saya ingin membatalkan (cancel) job yang stuck di antrean Redis atau memicu re-run job massal, agar antrean kembali lancar setelah kendala teknis teratasi.
- **US-ADM-05:** *Sebagai Admin Sistem*, saya ingin melihat log audit aktivitas (siapa mengubah apa dan dari IP mana), agar integritas dan keamanan sistem dapat ditelusuri secara forensik.

---

## 2. Kriteria Penerimaan (Acceptance Criteria - Gherkin)

```gherkin
Scenario: Admin Mengubah Status Adapter Marketplace
  Given admin membuka menu "/admin/marketplaces"
  When admin memilih "Tokopedia" dan mengubah status dari "ACTIVE" menjadi "DEGRADED"
  And memasukkan catatan "Perubahan class layout PDP sedang diinvestigasi"
  Then sistem memperbarui tabel "marketplaces"
  And scheduler otomatis melambatkan laju scraping (menaikkan delay throttle menjadi 10.000ms)
  And sistem mencatat tindakan admin ke dalam tabel "audit_logs"

Scenario: Admin Menginspeksi Raw Snapshot
  Given ada job scraping yang gagal dengan error "MissingPriceElement"
  When admin mengklik tombol "Lihat Snapshot Mentah" pada baris job
  Then sistem membaca file gzip HTML dari disk server ("/var/snapshots/aps/...")
  And menampilkan pratinjau DOM dan kode sumber HTML di browser dengan syntax highlighting
  And admin dapat meneliti elemen DOM yang hilang secara visual
```

---

## 3. Matriks Fitur Admin: PoC vs Fase 2

| Fitur Admin | Cakupan PoC (Minggu 1-2) | Cakupan Fase 2 (Produksi SaaS) |
|---|---|---|
| **Kelola User** | Database Seeder / CLI Command + Simple UI Form | Antarmuka CRUD User lengkap dengan reset password dan impersonation |
| **Kelola Kuota** | Input angka kuota per user di form admin | Sistem paket otomatis (Tiering billing & upgrade kuota otomatis) |
| **Kelola Adapter** | Toggle Active/Disabled via web toggle | Pengaturan konfigurasi JSON dinamis (selector, delay, proxy pool) |
| **Job Queue Control** | Tombol Re-Run pada job yang gagal | Kill job, antrean prioritas dinamis, dan purger antrean massal |
| **Snapshot Viewer** | Unduh file `.html.gz` via tautan dashboard | Built-in HTML Diff Viewer (membandingkan HTML sukses vs HTML gagal) |

---

## 4. Antarmuka API Khusus Administrator

| Method | Endpoint Path | Deskripsi Fungsi |
|---|---|---|
| `GET` | `/api/v1/admin/users` | Daftar seluruh tenant dan metrik kuota mereka |
| `PATCH` | `/api/v1/admin/users/{id}/quota` | Mengubah batas maksimal Watch Items pengguna |
| `GET` | `/api/v1/admin/marketplaces` | Monitoring status dan latency seluruh adapter |
| `PATCH` | `/api/v1/admin/marketplaces/{id}` | Mengubah status adapter (ACTIVE/DEGRADED/DISABLED) |
| `GET` | `/api/v1/admin/jobs/{id}/snapshot` | Mengambil data HTML/JSON mentah untuk debugging |
| `POST` | `/api/v1/admin/jobs/{id}/retry` | Memaksa eksekusi ulang job yang sebelumnya gagal |
| `GET` | `/api/v1/admin/audit-logs` | Mengambil linimasa aktivitas sistem dengan filter tanggal |

---

## 5. Skenario Pengujian (QA Test Cases)
- **TC-ADM-01:** Verifikasi pengguna biasa (Role: `CLIENT_USER`) yang mencoba mengakses endpoint `/api/v1/admin/*` langsung ditolak dengan kode status HTTP 403 Forbidden.
- **TC-ADM-02:** Verifikasi pengubahan status adapter menjadi `DISABLED` berhasil mencegah scheduler mengeksekusi job terkait di siklus berikutnya.

---

## 6. Pertanyaan Terbuka Dokumen 11
- [ ] Apakah diperlukan fitur *Impersonation* (Login Sebagai User Klien) untuk membantu tim support JalaninWeb mendiagnosa keluhan tampilan Jalanin Web? *(Rekomendasi: Terapkan pada Fase 2 dengan log audit ketat)*.
