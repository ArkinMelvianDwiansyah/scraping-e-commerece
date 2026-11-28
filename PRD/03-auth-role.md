# PRD 03: Autentikasi, Otorisasi (RBAC) & Manajemen API Key

**Kode Dokumen:** APS-PRD-03  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Security & Backend Architect

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan mekanisme keamanan akses sistem APS, mencakup autentikasi pengguna dashboard web berbasis session/cookie terenkripsi, otorisasi berbasis peran (*Role-Based Access Control*), dan penerbitan token *API Key* terenkripsi untuk integrasi mesin-ke-mesin (*machine-to-machine*) dengan ERP Jalanin Web. Sistem memisahkan secara ketat batas data antar-pengguna dan memberlakukan pembatasan laju (*rate limiting*) untuk mencegah penyalahgunaan.

---

## 1. User Stories

- **US-AUTH-01:** *Sebagai Admin Sistem*, saya ingin membuatkan akun terisolasi untuk klien Jalanin Web dengan batas kuota produk tertentu, agar klien dapat memantau data harga tanpa melihat data atau konfigurasi milik klien lain.
- **US-AUTH-02:** *Sebagai Manajer Procurement Jalanin Web*, saya ingin login ke web dashboard secara aman dan dapat mengatur produk yang dipantau, agar saya dapat mengecek fluktuasi harga bahan pokok setiap pagi.
- **US-AUTH-03:** *Sebagai Lead Engineer IT Jalanin Web*, saya ingin men-generate API Key khusus dengan hak akses baca, agar server ERP internal kami dapat menarik data harga terbaru secara terprogram setiap subuh.
- **US-AUTH-04:** *Sebagai Admin Sistem*, saya ingin mencabut (revoke) API Key yang dicurigai bocor secara instan, agar integritas sistem tetap terjaga tanpa memutus akun web pengguna.
- **US-AUTH-05:** *Sebagai Pengguna Terdaftar*, saya ingin dapat mereset password akun melalui email resmi atau admin reset, agar saya tetap dapat mengakses dashboard saat lupa kata sandi.

---

## 2. Kriteria Penerimaan (Acceptance Criteria - Gherkin)

### 2.1 Login Web Dashboard
```gherkin
Scenario: Login Sukses Pengguna Terdaftar
  Given pengguna berada di halaman login "/login"
  When pengguna memasukkan email "procurement@maka.co.id" dan password yang valid
  Then sistem memvalidasi hash password dengan Bcrypt/Argon2id
  And sistem menerbitkan session cookie bertanda HttpOnly, Secure, SameSite=Lax
  And pengguna diarahkan ke halaman "/dashboard"

Scenario: Login Gagal dengan Kredensial Salah
  Given pengguna berada di halaman login "/login"
  When pengguna memasukkan email valid tetapi password salah
  Then sistem menolak login dengan pesan "Email atau kata sandi tidak valid"
  And sistem mencatat percobaan gagal di audit log
  And jika gagal 5 kali berturut-turut, akun dikunci sementara selama 15 menit (Rate Limit IP)
```

### 2.2 Autentikasi API Key ERP
```gherkin
Scenario: Panggilan API dengan API Key Valid
  Given klien ERP mengirimkan request "GET /api/v1/watch-items"
  And request menyertakan header "X-API-Key: aps_live_8f7b...e4a1"
  When API Gateway menghitung hash SHA-256 dari kunci tersebut
  And menemukan record cocok di tabel "api_keys" dengan "is_active = TRUE"
  Then sistem mengizinkan request dan mengembalikan HTTP 200 OK
  And sistem memperbarui kolom "last_used_at" pada kunci terkait

Scenario: Panggilan API dengan API Key Tidak Valid / Dicabut
  Given request API menyertakan header "X-API-Key: aps_live_invalidkey"
  When API Gateway tidak menemukan hash yang cocok atau kunci bertanda "is_active = FALSE"
  Then sistem mengembalikan HTTP 401 Unauthorized dengan JSON error "ERR_UNAUTHORIZED"
```

---

## 3. Matriks Hak Akses (Role-Based Access Control)

| Fitur / Modul | Admin Sistem (JalaninWeb) | Client User (Jalanin Web) | Read-Only Viewer |
|---|:---:|:---:|:---:|
| **Kelola Semua Akun User** | Ya | Tidak | Tidak |
| **Kelola Adapter Marketplace** | Ya | Tidak | Tidak |
| **Lihat Global Log & Raw Snapshots** | Ya | Tidak | Tidak |
| **Tambah / Edit / Hapus Watch Items** | Ya | Ya (Milik Sendiri) | Tidak |
| **Jalankan Scraping Manual (Trigger)** | Ya | Ya (Kuota Terbatas) | Tidak |
| **Lihat Tabel Hasil & Grafik Riwayat** | Ya | Ya | Ya |
| **Ekspor CSV / XLSX** | Ya | Ya | Ya |
| **Generate & Revoke API Key** | Ya | Ya (Milik Sendiri) | Tidak |
| **Akses REST API via X-API-Key** | Ya | Ya | Tidak |

---

## 4. Mekanisme & Keamanan API Key

1. **Format API Key:**
   - Awalan (*Prefix*): `aps_live_` (untuk produksi) atau `aps_test_` (untuk staging).
   - Entropi: 40 karakter acak string kriptografis berkekuatan tinggi (CSPRNG).
   - Tampilan Lengkap: `aps_live_9a8f2c3e1b0d4f5a6b7c8d9e0f1a2b3c4d5e6f7a`
2. **Penyimpanan:**
   - Kunci mentah hanya ditampilkan **SATU KALI** saat pengguna menekan tombol "Generate New API Key".
   - Database hanya menyimpan:
     - `prefix`: 10 karakter pertama (untuk kemudahan identifikasi di dashboard).
     - `key_hash`: Nilai `SHA-256(raw_key)`.
3. **Pencabutan Instan (Revocation):**
   - User atau admin dapat mengklik tombol "Revoke". Status `is_active` berubah menjadi `FALSE`, dan seluruh request yang menggunakan kunci tersebut langsung ditolak dalam milidetik berikutnya.

---

## 5. Spesifikasi Teknis Keamanan

- **FR-AUTH-001:** Seluruh password pengguna disimpan menggunakan hashing **Bcrypt (cost 12)** atau **Argon2id**.
- **FR-AUTH-002:** Session web memiliki masa aktif maksimal 7 hari, dengan timeout inaktivitas 24 jam.
- **FR-AUTH-003:** Rate limiting diterapkan pada endpoint `/login`: Maksimal 5 percobaan gagal berturut-turut per IP memicu penguncian (lockout) sementara selama 15 menit.
- **FR-AUTH-004:** Isolasi data multi-tenant: Seluruh kueri basis data untuk user non-admin wajib menyertakan filter `WHERE user_id = :current_user_id`.

---

## 6. Skenario Pengujian (Test Scenarios)
1. Verifikasi brute-force blocking setelah 5 kali salah password berturut-turut.
2. Verifikasi pengguna Jalanin Web tidak dapat melihat atau memodifikasi Watch Items milik tenant lain.
3. Verifikasi request API tanpa header `X-API-Key` mengembalikan kode status HTTP 401.
4. Verifikasi API Key yang telah di-revoke langsung menghasilkan respon 401 pada percobaan berikutnya.

---

## 7. Pertanyaan Terbuka Dokumen 03
- [ ] Apakah Jalanin Web memerlukan fitur Single Sign-On (SSO) berbasis Google Workspace atau SAML di masa depan? *(Catatan: Masuk roadmap Fase Enterprise)*.
