# Kerangka Konsep, PRD, dan Rules: Web Scraping Harga

Nov 20, 2026 · @Arkin

## 1. Konsep

Platform web multi-user tempat user memasukkan produk yang ingin dipantau, lalu sistem mengambil data dari beberapa e-commerce secara terjadwal, menyimpan riwayatnya, dan menyajikannya lewat tabel, export CSV, dan API JSON. Bagian di bawah adalah kerangka: isi atau ubah sesuai keputusanmu.

### 1.1 Nama kerja dan satu kalimat nilai

- Nama kerja: \[isi\]
- Satu kalimat nilai: \[isi, contoh: "Pantau harga produk dari banyak e-commerce tanpa cek manual"\]

### 1.2 Masalah yang diselesaikan

| Masalah | Dampak | Cara produk menyelesaikan |
| --- | --- | --- |
| Cek harga manual di banyak e-commerce | Lambat, tidak konsisten | Scraping terjadwal otomatis |
| Data tidak punya riwayat | Tren harga tidak terlihat | Simpan riwayat tiap pengambilan |
| Data sulit masuk ke sistem internal | Input ulang manual | Export CSV dan API JSON ke ERP |
| \[isi\] | \[isi\] | \[isi\] |

### 1.3 Target user

| Segmen | Kebutuhan utama | Contoh |
| --- | --- | --- |
| Tim procurement / supply chain | Pantau harga bahan baku | Jalanin Web (calon klien) |
| Tim finance | Laporan tren harga | \[isi\] |
| \[isi\] | \[isi\] | \[isi\] |

### 1.4 Prinsip desain

- **Stabil dan konsisten di atas lengkap**: lebih baik sedikit field yang akurat daripada banyak field yang sering rusak.
- **Scraper terpisah dari web**: web hanya remote control, scraper bisa jalan dan diuji sendiri.
- **Satu adapter per e-commerce**: satu rusak tidak menjatuhkan yang lain.
- **Hanya halaman publik**: tidak menembus login atau proteksi akses; jalur lain lewat API resmi atau sumber data alternatif.
- **Data bisa ditelusuri**: simpan data mentah dan waktu pengambilan tiap record.
- &#91;isi prinsip tambahan\]

### 1.5 Ruang lingkup

| Area | PoC (target hari ini sampai 1-2 minggu) | Tahap 2 |
| --- | --- | --- |
| E-commerce | 1-2 platform | Tambah platform |
| Produk | 5-10 produk | Tidak dibatasi (sesuai paket) |
| Output | CSV + API JSON | Dashboard lengkap, laporan, notifikasi |
| User | 1 akun | Multi-user dan role |
| Web | Daftar produk, tabel harga, export | Grafik riwayat, import CSV, pengaturan detail |
| \[isi\] | \[isi\] | \[isi\] |

### 1.6 Di luar lingkup

- &#91;isi, contoh: menembus login atau anti-bot, data pribadi pembeli, transaksi atas nama user\]

### 1.7 Pertanyaan terbuka

- [ ] Model bisnis: proyek sekali jadi, langganan, atau keduanya?
- [ ] Produk ini khusus Jalanin Web atau dibuat multi-tenant untuk klien lain?
- [ ] Platform pertama yang diuji: Shopee, Tokopedia, atau yang lain?
- [ ] Format data yang diterima ERP Jalanin Web?

## 2. PRD

Kerangka PRD satu dokumen. Setelah diisi, bagi menjadi dokumen modular (lihat 2.10) untuk dipakai AI coding agent.

### 2.1 Tujuan dan metrik keberhasilan

| Tujuan | Metrik | Target PoC |
| --- | --- | --- |
| Data harga akurat | Selisih harga di sistem vs halaman asli | \[isi\] |
| Pengambilan konsisten | Tingkat keberhasilan job scraping | \[isi, contoh: 95%\] |
| Mudah dipakai non-teknis | Waktu dari register sampai hasil pertama | \[isi\] |
| Siap integrasi | ERP bisa menarik data lewat API | Ya/tidak |

### 2.2 Role dan hak akses

| Role | Hak |
| --- | --- |
| Admin (kamu) | Kelola semua user, e-commerce, adapter, job, lihat log |
| User | Kelola produk pantauan sendiri, lihat hasil, export, API key |
| \[isi, contoh: viewer\] | \[isi\] |

### 2.3 Modul dan fitur

| ID | Modul | Fitur | Prioritas |
| --- | --- | --- | --- |
| M1 | Auth | Register, login, reset password | PoC |
| M2 | Produk pantauan | Tambah lewat kata kunci atau link, pilih e-commerce, aktif/nonaktif | PoC |
| M3 | Penjadwalan | Pilih frekuensi (harian/mingguan), jalankan manual | PoC |
| M4 | Hasil | Tabel harga terbaru, filter, status "terakhir diperbarui" | PoC |
| M5 | Riwayat dan grafik | Tren harga per produk | Tahap 2 |
| M6 | Import / export | Import daftar produk (CSV/Excel), export hasil (CSV/Excel) | PoC (export), Tahap 2 (import) |
| M7 | API | Endpoint JSON, API key per user | PoC |
| M8 | Monitoring | Status job, notifikasi gagal (WA/email) | PoC (dasar) |
| M9 | Admin | Kelola user, adapter, log, kuota | Tahap 2 |
| M10 | Matching produk (AI) | Samakan produk lintas e-commerce | Tahap 2 |

### 2.4 Alur utama user

1. Register atau login.
2. Tambah produk pantauan (kata kunci atau link) dan pilih e-commerce.
3. Pilih field dan frekuensi.
4. Sistem menjalankan job, hasil masuk ke tabel.
5. User melihat hasil, export CSV, atau tarik lewat API.
6. Kalau job gagal, user melihat status dan admin mendapat notifikasi.

### 2.5 Kebutuhan data (entitas)

- users, roles, api\_keys
- marketplaces (daftar e-commerce dan status adapter)
- watch\_items (produk yang dipantau per user)
- scrape\_jobs (jadwal, status, durasi, error)
- scrape\_results (hasil per pengambilan)
- price\_history (riwayat harga per produk)
- raw\_snapshots (HTML/JSON mentah untuk debug)
- audit\_logs
- &#91;isi entitas tambahan\]

### 2.6 Field data yang diambil

| Field | Tipe | Wajib | Catatan |
| --- | --- | --- | --- |
| Nama produk | teks | Ya |  |
| Merek | teks | Tidak | Bisa dinormalisasi |
| Harga saat ini | angka (IDR) | Ya |  |
| Harga coret / diskon | angka / persen | Tidak |  |
| Jumlah terjual | angka | Tidak | Tergantung platform |
| Rating dan ulasan | angka | Tidak |  |
| Nama dan lokasi toko | teks | Tidak |  |
| Stok | angka / status | Tidak | Tidak semua platform |
| URL produk | teks | Ya |  |
| Waktu pengambilan | timestamp | Ya |  |
| \[isi\] | \[isi\] | \[isi\] | \[isi\] |

### 2.7 Endpoint API

| Method | Path | Fungsi |
| --- | --- | --- |
| GET | /api/v1/products | Daftar produk pantauan |
| GET | /api/v1/products/{id}/prices | Harga terbaru dan riwayat |
| GET | /api/v1/results | Hasil terbaru dengan filter (e-commerce, tanggal) |
| POST | /api/v1/watch-items | Tambah produk pantauan |
| POST | /api/v1/jobs/run | Jalankan scraping manual |
| \[isi\] | \[isi\] | \[isi\] |

### 2.8 Kebutuhan non-fungsional

| Aspek | Kebutuhan |
| --- | --- |
| Keandalan | Retry otomatis, adapter terisolasi, validasi hasil |
| Kinerja | \[isi: batas waktu per job, jumlah job paralel\] |
| Keamanan | Hash password, API key per user, rate limit API, isolasi data antar user |
| Kepatuhan | Hanya data publik, rate limit pelan, ikuti ketentuan platform |
| Observabilitas | Log per job, metrik keberhasilan, alert kegagalan |
| Deploy | \[isi, contoh: VPS dengan aaPanel\] |

### 2.9 Risiko

| Risiko | Peluang | Mitigasi |
| --- | --- | --- |
| Platform berubah tampilan, parser rusak | Tinggi | Adapter terpisah, data mentah, tes harian, notifikasi |
| Anti-bot memblokir pengambilan | Tinggi | Rate limit pelan, halaman publik saja, sumber alternatif atau API resmi |
| Data tidak konsisten antar platform | Sedang | Skema standar, validasi, normalisasi satuan |
| Scope membengkak | Sedang | Batasi PoC, tahap 2 terpisah |
| \[isi\] | \[isi\] | \[isi\] |

### 2.10 Rencana dokumen PRD modular

| No | Dokumen | Isi | Status |
| --- | --- | --- | --- |
| 00 | Overview | Ringkasan, glosarium, ruang lingkup | Belum |
| 01 | Arsitektur | Komponen, alur data, deployment | Belum |
| 02 | Database | Skema, relasi, indeks | Belum |
| 03 | Auth dan role | Register, login, hak akses | Belum |
| 04 | Scraper core | Adapter, antrean, retry, validasi | Belum |
| 05 | Adapter e-commerce | Spesifikasi per platform | Belum |
| 06 | Produk pantauan | Fitur dan UI | Belum |
| 07 | Hasil dan riwayat | Tabel, grafik, filter | Belum |
| 08 | Import / export | Format dan aturan | Belum |
| 09 | API | Kontrak endpoint, autentikasi | Belum |
| 10 | Monitoring | Log, alert, status job | Belum |
| 11 | Admin | Kelola user dan adapter | Belum |
| 12 | UI/UX | Halaman, komponen, alur | Belum |
| 13 | Tes dan QA | Skenario, data uji | Belum |
| 14 | Deployment dan rencana rilis | Server, CI, tahapan | Belum |

## 3. Rules

Aturan ini berlaku untuk pengerjaan, termasuk saat memakai AI coding agent. Setelah diisi, salin ke file rules proyek (misalnya `CLAUDE.md`).

### 3.1 Aturan scraping dan kepatuhan

- Hanya ambil data dari halaman yang bisa dibuka publik tanpa login.
- Jangan menembus Cloudflare, CAPTCHA, login, atau proteksi akses lain; kalau sumber tidak bisa diambil wajar, tandai "tidak didukung" dan cari jalur alternatif (API resmi, sumber data lain).
- Rate limit pelan dan jadwal wajar; tidak ada pengambilan agresif atau paralel berlebihan.
- Jangan mengambil data pribadi pembeli.
- Setiap adapter mencatat sumber URL dan waktu pengambilan.
- &#91;isi aturan tambahan\]

### 3.2 Aturan arsitektur

- Scraper adalah service Python terpisah dari web; keduanya berkomunikasi lewat database dan antrean job, bukan saling memanggil kode.
- Satu adapter per e-commerce, semua mengimplementasikan antarmuka yang sama dan menghasilkan skema data standar.
- Parser dan fetcher dipisah: fetcher mengambil HTML/JSON, parser mengubahnya jadi field.
- Simpan data mentah tiap pengambilan untuk debug.
- Stack: scraper Python + Playwright (`httpx` bila ada endpoint ringan), antrean Celery atau Arq + Redis, database PostgreSQL, web \[pilih: Laravel + Alpine.js + Tailwind atau Next.js\].

### 3.3 Aturan kode

- Python: type hints, format dan lint otomatis, tes untuk setiap parser memakai contoh HTML tersimpan.
- Tidak ada rahasia di kode: kredensial, API key, dan token lewat environment variable.
- Perubahan skema database selalu lewat migrasi.
- Fungsi kecil dan bernama jelas; error ditangani eksplisit, tidak ditelan diam-diam.
- &#91;isi konvensi penamaan, struktur folder, gaya commit\]

### 3.4 Aturan data

- Harga disimpan sebagai angka dalam IDR, bukan teks; satuan dan ukuran dinormalisasi.
- Data tidak valid (harga kosong, nol, atau melonjak tidak wajar) ditandai dan tidak langsung menimpa data baik.
- Riwayat tidak dihapus; perubahan harga selalu menambah baris baru.
- Semua timestamp disimpan dalam UTC, ditampilkan dalam WIB.
- &#91;isi kebijakan retensi data\]

### 3.5 Aturan keamanan

- Data antar user terisolasi: setiap query dibatasi oleh pemilik data.
- Password di-hash, API key bisa dicabut, endpoint API diberi rate limit.
- Validasi semua input user, terutama link produk (hanya domain e-commerce yang didukung).
- Log tidak memuat data sensitif.

### 3.6 Aturan kerja dengan AI coding agent

- Kerjakan per modul sesuai dokumen PRD modular; jangan melompat ke modul lain tanpa diminta.
- Baca dokumen terkait sebelum mengubah kode, dan perbarui dokumen jika perilaku berubah.
- Jangan menambah fitur di luar ruang lingkup PoC.
- Setiap perubahan disertai tes atau cara verifikasi.
- Kalau ada ketidakjelasan kebutuhan, tanya dulu, jangan menebak.
- &#91;isi aturan tambahan\]

### 3.7 Definisi selesai (Definition of Done)

- [ ] Fitur sesuai PRD dan lolos tes
- [ ] Parser diuji dengan contoh HTML nyata dari tiap platform
- [ ] Error dan kegagalan job tercatat dan ada notifikasi
- [ ] Dokumen modul terkait sudah diperbarui
- [ ] Dicoba end-to-end: tambah produk, job jalan, hasil muncul, export, API

## 4. Prompt untuk AI: pendalaman konsep, PRD, dan rules

Salin isi kotak di bawah ke AI kamu bersama isi bagian 1-3 di atas. Ganti bagian dalam kurung siku sesuai kondisimu.

```markdown
# PERAN
Kamu adalah Senior Product Manager sekaligus Software Architect dengan pengalaman membangun platform web scraping dan data pipeline untuk pasar Indonesia. Kamu menulis dokumen yang detail, tegas, dan langsung bisa dieksekusi oleh AI coding agent tanpa perlu menebak.

# KONTEKS
Saya founder agensi web development (JalaninWeb) dan bekerja di bidang network engineering. Saya ingin membangun platform web scraping harga produk dari beberapa e-commerce Indonesia.

Calon klien pertama: Jalanin Web, perusahaan yang ingin menarik harga produk bahan pokok (minyak goreng, telur, dll.) dari e-commerce secara rutin. Kebutuhan mereka: output API JSON langsung ke ERP (CSV sebagai cadangan), produk bisa banyak, dan kebutuhan akan bertambah dari tim finance dan supply chain. Mereka masih tahap eksplorasi vendor, jadi saya menyiapkan PoC dulu.

Konsep produk: user register/login ke website, memasukkan produk yang ingin dipantau (kata kunci atau link) dan memilih e-commerce, field data, serta frekuensi. Sistem menjalankan scraping terjadwal, menyimpan riwayat harga, lalu menampilkan hasil di tabel/grafik dan menyediakan export serta API.

Data yang ingin diambil sebanyak mungkin yang tersedia di halaman produk publik: nama, merek, kategori, varian/ukuran, harga, harga coret, diskon, jumlah terjual, rating, jumlah ulasan, nama toko, lokasi toko, jenis toko, stok (jika tampil), opsi pengiriman, URL, waktu pengambilan.

Preferensi teknologi saya: scraper Python + Playwright; web boleh Laravel + Alpine.js + Tailwind atau Next.js; database PostgreSQL; antrean Celery/Arq + Redis; deploy ke VPS [aaPanel / lainnya]. Saya biasa bekerja dengan pendekatan PRD-first: dokumen PRD modular (00-14) disusun lengkap sebelum coding, lalu dieksekusi dengan AI coding agent.

# INPUT
Di bawah prompt ini saya lampirkan dokumen kerangka berisi: (1) Konsep, (2) PRD, (3) Rules. Anggap itu draf awal yang boleh dikritik, diperbaiki, dan diperluas. Bagian bertanda [isi] belum saya putuskan.

# TUGAS
Tingkatkan kerangka itu menjadi paket dokumen yang lengkap dan detail. Kerjakan bertahap sesuai urutan di bagian PROSES.

## Dokumen yang harus dihasilkan
1. Konsep final: nama kerja (beri 5 opsi), value proposition, masalah, segmen user, positioning, prinsip desain, ruang lingkup PoC vs tahap 2, di luar lingkup, model bisnis (opsi sekali jadi vs langganan beserta kerangka paket), dan metrik keberhasilan yang terukur.
2. PRD modular 00-14 (satu dokumen per modul, masing-masing berdiri sendiri): 00 Overview, 01 Arsitektur, 02 Database, 03 Auth dan role, 04 Scraper core, 05 Adapter e-commerce, 06 Produk pantauan, 07 Hasil dan riwayat, 08 Import/export, 09 API, 10 Monitoring dan notifikasi, 11 Admin, 12 UI/UX, 13 Tes dan QA, 14 Deployment dan rencana rilis.
3. Rules proyek siap pakai (format CLAUDE.md / AGENTS.md) untuk AI coding agent.
4. Roadmap implementasi: urutan pengerjaan per fase, estimasi relatif (S/M/L), dependensi, dan kriteria lulus tiap fase.

## Isi minimal tiap dokumen PRD modular
- Tujuan modul dan batasnya (apa yang termasuk dan tidak).
- User story dengan format "Sebagai [role], saya ingin [aksi], agar [manfaat]".
- Kriteria penerimaan (acceptance criteria) yang bisa diuji, format Given-When-Then.
- Alur normal, alur alternatif, dan penanganan error.
- Aturan bisnis dan validasi, termasuk batas angka (contoh: jumlah produk per user, frekuensi minimum).
- Kebutuhan data: tabel, kolom, tipe, constraint, indeks.
- Kontrak API untuk modul itu: method, path, parameter, contoh request dan response, kode error.
- Kebutuhan UI: halaman, komponen, state (kosong, loading, error, sukses).
- Kebutuhan non-fungsional khusus modul.
- Dependensi ke modul lain.
- Skenario tes dan data uji.
- Pertanyaan terbuka dan asumsi.

## Detail khusus yang wajib ada
- Arsitektur: diagram komponen dan alur data dari job terjadwal sampai hasil tampil/API; pemisahan scraper dari web; strategi antrean, retry, timeout, dan idempotensi job.
- Database: skema lengkap (users, roles, api_keys, marketplaces, watch_items, scrape_jobs, scrape_results, price_history, raw_snapshots, audit_logs, dan lainnya yang perlu), relasi, indeks, strategi riwayat harga, dan kebijakan retensi data.
- Scraper core: antarmuka adapter standar, pemisahan fetcher dan parser, skema data standar, validasi hasil (harga kosong/nol/melonjak), normalisasi satuan dan ukuran, deteksi perubahan tampilan halaman, dan strategi fallback.
- Adapter per e-commerce: untuk tiap platform, daftar field yang tersedia di halaman publik, tingkat keandalan tiap field, kebutuhan JavaScript rendering, risiko pembatasan akses, dan jalur alternatif (API resmi, sumber data lain seperti data harga pangan resmi). Tandai dengan jelas mana yang belum terverifikasi dan perlu diuji.
- Pencocokan produk lintas e-commerce (menyamakan "Bimoli 2L" dengan "Minyak Goreng Bimoli 2 Liter"): pendekatan aturan, fuzzy matching, dan bantuan AI, beserta cara mengukur akurasinya.
- API: autentikasi API key, rate limit, paginasi, filter, versi, format error, dokumentasi OpenAPI, dan format payload yang mudah dikonsumsi ERP.
- Monitoring: metrik (tingkat keberhasilan job, durasi, jumlah data, selisih harga tidak wajar), alert ke WhatsApp/email, dan halaman status untuk user.
- UI/UX: daftar halaman, wireframe dalam bentuk teks, alur tiap fitur, dan aturan tampilan status data ("terakhir diperbarui", sukses/gagal).
- Keamanan dan kepatuhan: isolasi data antar user, perlindungan API key, rate limit, validasi link input, dan aturan pengambilan data.
- Tes: strategi unit test untuk parser dengan contoh HTML tersimpan, tes integrasi, tes end-to-end, dan cara memantau regresi saat platform berubah.
- Deployment: topologi server, environment, backup, CI/CD, dan prosedur rilis PoC.

# BATASAN
- Scraper hanya mengambil data dari halaman yang bisa dibuka publik tanpa login. Jangan merancang atau menyarankan cara menembus Cloudflare, CAPTCHA, login, atau proteksi akses lain. Kalau suatu sumber tidak bisa diambil secara wajar, rancang jalur alternatif (API resmi, sumber data lain, penyedia data pihak ketiga) dan tandai sumber itu sebagai berisiko.
- Jangan mengambil data pribadi pembeli.
- Jangan mengarang fakta tentang struktur halaman, API, atau kebijakan platform. Kalau belum pasti, tulis "perlu diverifikasi" dan masukkan ke daftar pengujian.
- Jangan mengubah keputusan yang sudah saya tulis tanpa menyebut alasannya.
- Jaga lingkup PoC tetap kecil; fitur tahap 2 ditandai jelas dan tidak dicampur.
- Tulis dalam Bahasa Indonesia, istilah teknis boleh bahasa Inggris. Gaya tegas, tidak bertele-tele, tanpa basa-basi.

# PROSES
1. Baca seluruh kerangka. Sebelum menulis, ajukan maksimal 10 pertanyaan klarifikasi yang paling berpengaruh pada desain (kelompokkan, beri opsi jawaban, tandai yang kamu rekomendasikan). Berhenti dan tunggu jawaban saya.
2. Setelah saya jawab, buat daftar asumsi dan keputusan arsitektur utama beserta alternatif dan alasannya. Tunggu persetujuan saya.
3. Hasilkan Konsep final, lalu PRD modul satu per satu mulai dari 00. Setelah tiap 2-3 modul, berhenti dan tanya apakah ada yang perlu diubah sebelum lanjut.
4. Hasilkan Rules proyek dan Roadmap.
5. Terakhir, lakukan peninjauan mandiri: cek konsistensi antar dokumen (nama tabel, endpoint, istilah), cari celah atau kebutuhan yang terlewat, dan daftar risiko teratas. Perbaiki yang kamu temukan lalu laporkan perubahannya.

# FORMAT KELUARAN
- Satu file Markdown per dokumen, penamaan 00-overview.md, 01-arsitektur.md, dan seterusnya, plus konsep.md, rules.md (CLAUDE.md), dan roadmap.md.
- Gunakan heading bernomor, tabel untuk data terstruktur, dan blok kode untuk skema, payload, dan contoh.
- Setiap dokumen diawali ringkasan 3-5 kalimat dan diakhiri daftar pertanyaan terbuka.
- Beri ID unik pada setiap kebutuhan (contoh: FR-SCR-001) agar bisa dirujuk antar dokumen dan tes.
- Beri tanda [ASUMSI] dan [PERLU DIVERIFIKASI] pada hal yang belum pasti.

# KRITERIA KUALITAS
- Seorang AI coding agent yang hanya membaca dokumen ini bisa membangun modulnya tanpa bertanya lagi.
- Tidak ada istilah atau tabel yang dipakai di satu dokumen tapi tidak didefinisikan di dokumen lain.
- Setiap fitur punya kriteria penerimaan yang bisa diuji.
- Risiko terbesar (perubahan tampilan platform, pembatasan akses, data tidak konsisten) punya mitigasi konkret.
- Ruang lingkup PoC bisa selesai dalam 1-2 minggu kerja.

Mulai dari langkah 1 sekarang.
```

Tips pemakaian: tempel prompt ini di awal percakapan, lalu lampirkan atau tempel bagian 1-3 dokumen ini di bawahnya. Kalau AI-nya punya batas panjang jawaban, minta ia mengerjakan satu dokumen per pesan.
