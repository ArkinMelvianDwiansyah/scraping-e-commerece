# Spesifikasi Dashboard Analitik untuk Tim Sales (APS)

Nov 22, 2026 · @Arkin

## 1. Temuan dari tampilan saat ini

Pondasi scraping sudah jalan, tetapi beberapa masalah data di layar membuat chart menyesatkan bagi tim sales; perbaiki ini sebelum menambah chart baru. Yang sudah baik: filter platform, saran kata kunci cepat, badge kesegaran data, harga per satuan di Produk Pantauan, dan riwayat append-only.

| # | Temuan di layar | Dampak untuk tim sales | Perbaikan |
| --- | --- | --- | --- |
| 1 | Mode keyword menampilkan semua harga sebagai "/PCS": sachet Rp 9.900 dan biji kopi 100 g Rp 46.999 dihitung setara | "Harga termurah Rp 9.900" adalah sachet, bukan pembanding yang adil | Ambil ukuran dari judul/varian, hitung harga per 100 g, per liter, atau per kg; tandai sachet dan bundle |
| 2 | Baris 1-9 identik (Kopi Celup Kintamani, Second Step, Rp 9.900), baris 10-15 identik (MKND) | Rata-rata pasar Rp 155.484 dan chart "Top 15 termurah" terdistorsi duplikat | Deduplikasi per ID produk (dan varian) sebelum dihitung |
| 3 | Bar chart "Perbandingan Harga per Satuan" mencampur Rp/PCS (SunCo 38.500), Rp/liter (Bimoli), dan Rp/kg (beras) di satu sumbu | Batang tidak bisa dibandingkan; SunCo di Produk Pantauan Rp 19.250/liter tapi di Riwayat Rp 38.500/PCS | Satu chart = satu satuan; normalisasi dengan `unit_category` yang sama di semua halaman |
| 4 | Line chart memuat 3 produk berbeda skala, titik berjarak menit (18.50 sampai 19.40), beras hanya 2 titik | Tidak ada tren yang bisa dibaca | Satu produk per chart atau indeks perubahan (%), sumbu X harian |
| 5 | Riwayat menampilkan "0 terjual", rating "-", toko SunCo "- (-)"; mode keyword menampilkan "250+ terjual" dan 5 bintang | Field penjualan, rating, dan toko tidak konsisten antar mode; "5 bintang" dengan 3 terjual tidak bermakna | Satukan pipeline URL dan keyword; tampilkan jumlah ulasan di samping rating; tandai "tidak tersedia" bukan 0 |
| 6 | Produk Pantauan berisi 13 item tapi hanya 3 produk unik ("Bimoli 2L Fixture Pipeline Test", "Minyak Goreng SunCo 2L Test" berulang); scrape 3 kali dalam 3 menit | Data uji bercampur data nyata; tim sales melihat duplikat | Unique constraint `(user_id, URL)`, bersihkan data uji, pisahkan lingkungan uji |
| 7 | Tombol "Set Cookie Shopee" | Memakai cookie akun yang login berarti mengakses di balik login, bertentangan dengan `rules.md` dan berisiko pada akun dan klien | Hapus; biarkan Shopee standby sampai ada jalur resmi (Affiliate/Open API) atau dinyatakan tidak didukung di PoC |
| 8 | Scraping 500 data berlabel "real-time" dan hasilnya tidak terlihat tersimpan sebagai pencarian | Tim sales tidak bisa membuka ulang atau membandingkan hasil pencarian kemarin | Jalankan sebagai job dengan status progres; simpan tiap pencarian sebagai "Riset Pasar" yang bisa dibuka ulang (perlu dicek di kode) |
| 9 | Menu "Roadmap Fitur" dengan label "Soon" tampil di sidebar akun klien | Menampilkan fitur yang belum ada ke pengguna klien | Sembunyikan untuk akun non-admin |
| 10 | Tombol "Export CSV" di header muncul di semua halaman tanpa tahu apa yang diekspor | User bingung isi file | Ekspor mengikuti konteks halaman dan filter aktif, dengan nama file yang menyebut kontennya |

## 2. Kebutuhan tim sales

Tim sales membutuhkan jawaban atas 14 pertanyaan, dan setiap pertanyaan harus berujung pada satu metrik dan satu tampilan. Asumsi: tim sales menjual produk sejenis dan memantau kompetitor untuk menentukan harga dan promo; asumsi ini perlu dikonfirmasi lewat pertanyaan di bagian 8. Kode C1-C15 merujuk ke katalog chart di bagian 4.

| # | Pertanyaan yang diajukan sales | Metrik yang menjawab | Tampilan |
| --- | --- | --- | --- |
| 1 | Harga kami mahal atau murah dibanding pasar? | Posisi harga (persentil), selisih terhadap median per satuan | C2, C3 |
| 2 | Berapa harga yang wajar untuk ditawarkan? | Median, rentang P25-P75, harga per satuan | C3, C4 |
| 3 | Siapa kompetitor termurah dan di mana mereka? | Peringkat harga per satuan, toko, kota | C6, tabel pasar |
| 4 | Siapa yang menurunkan atau menaikkan harga hari ini? | Perubahan harga 24 jam / 7 hari per toko | C5 |
| 5 | Siapa pemain utama untuk produk ini? | Pangsa listing dan estimasi pangsa penjualan per toko dan merek | C7 |
| 6 | Siapa yang paling laku dan seberapa cepat? | Total terjual, laju jual per hari | C6, C14 |
| 7 | Promo apa yang dijalankan kompetitor dan seberapa sering? | Frekuensi dan kedalaman diskon, label promo | C9 |
| 8 | Kapan stok kompetitor habis (peluang)? | Status stok, durasi stok habis | C10 |
| 9 | Apakah harga pasar sedang naik atau turun? | Indeks harga median (basis 100), tren 7/30/90 hari | C4, C15 |
| 10 | Kota mana yang jadi basis kompetitor? | Sebaran lokasi toko dan rata-rata harga per kota | C8 |
| 11 | Produk apa yang punya celah (rating buruk, ulasan sedikit, harga tinggi)? | Rating, jumlah ulasan, harga | C11 |
| 12 | Ada produk atau toko baru yang masuk? | Listing baru dan hilang per periode | C12 |
| 13 | Platform mana yang lebih murah atau lebih ramai? | Median harga dan total terjual per platform | C13 |
| 14 | Apa yang harus saya lakukan hari ini? | Daftar alert dan rekomendasi prioritas | Ringkasan Sales, alert |

## 3. Struktur menu dan halaman Dashboard

Menu disusun ulang menjadi lima grup berdasarkan pekerjaan sales, bukan berdasarkan fitur teknis, dan sepuluh halaman baru ditambahkan.

&#91;embedded content: struktur menu baru · 5 grup, 16 halaman\]

Halaman berwarna accent adalah halaman baru; Ringkasan Sales menggantikan Dashboard sebagai halaman pembuka.

Tiga nama diganti ke bahasa sales: "Scraping Komparasi Pasar" menjadi "Pencarian Keyword", "Grafik dan Analitik" menjadi "Tren Harga", dan "Riwayat Scraping" menjadi "Riwayat Data". Item "Roadmap Fitur" dan "Cookie Shopee" dihapus dari menu akun klien.

### 3.1 Halaman Ringkasan Sales (pengganti Dashboard)

Halaman ini menjawab "apa yang berubah dan apa yang harus saya kerjakan" dalam satu layar. Isi kotak hanya penanda posisi; nilai angka diisi dari data.

```text
+--------------------------------------------------------------------------------+
| Filter: [Produk v] [Periode v] [Platform v] [Satuan v]                         |
| Data diperbarui: <tanggal, jam WIB>            Kualitas data: <persen>          |
+--------------------------------------------------------------------------------+
| KPI (C1)                                                                       |
| [Median pasar] [Posisi harga kita] [Termurah] [Perubahan 24 jam] [Kompetitor] [Alert] |
+-----------------------------------------+--------------------------------------+
| AKSI HARI INI                           | PERUBAHAN HARGA TERBESAR (C5)        |
| 1. <kejadian> + alasan   [Lihat][Abaikan]| batang divergen per toko             |
| 2. <kejadian> + alasan   [Lihat][Abaikan]|                                      |
| 3. <kejadian> + alasan   [Lihat][Abaikan]|                                      |
+-----------------------------------------+--------------------------------------+
| POSISI HARGA KITA (C2)                  | TREN MEDIAN 30 HARI (C4)             |
+-----------------------------------------+--------------------------------------+
| KOMPETITOR YANG DITANDAI: toko | harga | selisih | promo | stok | tren 7 hari    |
+--------------------------------------------------------------------------------+
```

- Urutan blok mengikuti urutan keputusan: KPI, aksi hari ini, perubahan harga, posisi dan tren, lalu kompetitor.
- Kalau produk kita belum diunggah, blok posisi harga diganti panduan onboarding tiga langkah.
- Setiap blok punya tautan "Buka detail" yang membawa filter aktif ke halaman terkait.

## 4. Katalog chart

Lima belas komponen di bawah cukup untuk menjawab 14 pertanyaan tim sales; tiga yang paling dulu dibangun adalah C1, C2, dan C4. Semua chart memakai data yang sudah dideduplikasi dan dinormalisasi per satuan (bagian 6).

| Kode | Chart dan tipe | Sumbu dan data | Interaksi dan filter | Cara membaca |
| --- | --- | --- | --- | --- |
| C1 | Kartu KPI (6 kartu) | Median harga pasar, posisi harga kita (persentil), termurah (dengan toko), perubahan median vs kemarin, jumlah kompetitor aktif, alert aktif | Klik kartu membuka halaman terkait; delta vs periode sebelumnya; sparkline 14 hari | Angka besar, delta berwarna plus ikon panah, tooltip definisi metrik |
| C2 | Posisi harga kita (bar horizontal berurut) | X: Rp per satuan. Y: tiap toko/listing. Garis median; penanda produk kita | Filter ukuran/varian, platform, jenis toko; klik batang membuka profil toko | Batang kita di accent, kompetitor abu; judul memuat temuan, misal "Harga kami 12% di atas median" |
| C3 | Distribusi harga (histogram + box plot) | X: bin harga per satuan. Y: jumlah listing. Box: min, P25, median, P75, maks | Toggle platform, sembunyikan outlier, penanda harga kita | Jumlah sampel (n) tampil di judul; outlier diberi label, bukan dibuang diam-diam |
| C4 | Tren harga (line + band) | X: tanggal. Y: median Rp per satuan, band P25-P75, garis produk kita | Rentang 7/30/90 hari/semua; overlay PIHPS; anotasi promo dan lonjakan | Satu satuan per chart; hover memuat tanggal, median, n listing |
| C5 | Perubahan harga terbaru (bar divergen) | X: persen perubahan. Y: toko/produk. Periode 24 jam atau 7 hari | Ambang minimal (misal 5%), filter platform; tabel di bawah: harga lama, harga baru, selisih | Turun dan naik dibedakan oleh arah batang dan ikon, bukan warna saja |
| C6 | Harga vs penjualan (bubble) | X: Rp per satuan. Y: total terjual (skala log). Ukuran: jumlah ulasan. Warna: platform | Kuadran: murah-laku, mahal-laku, murah-sepi, mahal-sepi; klik titik membuka detail toko | Label empat kuadran; titik produk kita ditandai; total terjual ditandai "estimasi" bila dibulatkan |
| C7 | Pangsa pemain (bar bertumpuk atau treemap) | Pangsa listing dan estimasi pangsa terjual per toko, merek, atau kota; 10 teratas + "lainnya" | Toggle toko/merek/kota, metrik listing atau terjual | Diberi label "estimasi"; jangan dibaca sebagai pangsa pasar resmi |
| C8 | Sebaran lokasi (bar horizontal) | Y: kota. X: jumlah listing; kolom kedua median harga | Urut berdasarkan jumlah atau harga; peta provinsi di tahap 2 | Lokasi toko berasal dari halaman, kosong ditandai "tidak diketahui" |
| C9 | Heatmap promo | Baris: 15 toko teratas. Kolom: 30 hari. Sel: persen diskon | Hover memuat label promo (flash sale, voucher); ringkasan frekuensi dan rata-rata diskon per toko | Sel kosong = tidak ada diskon, sel abu = data tidak ada |
| C10 | Timeline stok habis (Gantt) | Baris: toko/produk. Batang: periode status stok habis | Filter toko, durasi minimum | Hanya tampil untuk produk yang dipantau rutin; butuh scrape harian |
| C11 | Rating vs harga (scatter) | X: Rp per satuan. Y: rating. Ukuran: jumlah ulasan | Zona "celah" (rating di bawah ambang, ulasan di atas ambang) yang bisa diatur | Rating tanpa jumlah ulasan dianggap tidak andal, ditampilkan pudar |
| C12 | Listing baru dan hilang (bar bertumpuk mingguan) | X: minggu. Y: jumlah listing baru dan hilang | Klik batang membuka daftar listing | Listing "baru" = pertama kali terlihat, bukan tanggal rilis sebenarnya |
| C13 | Perbandingan platform (grouped bar) | Median Rp per satuan, jumlah listing, total terjual per platform | Pilih metrik; hanya platform aktif | Platform standby tidak ditampilkan sebagai nol |
| C14 | Laju penjualan (line) | X: tanggal. Y: selisih "terjual" per hari untuk 5 toko teratas | Pilih toko; rentang 7/30 hari | Hanya akurat untuk produk bervolume kecil-menengah karena pembulatan "1 rb+" |
| C15 | Indeks harga vs PIHPS (line, basis 100) | X: tanggal. Y: indeks median marketplace dan harga acuan PIHPS | Pilih komoditas dan wilayah acuan | Hanya komoditas pangan; selisih ditampilkan sebagai area |

### Aturan untuk semua chart

- Satu chart memakai satu satuan; kalau pilihan satuan berbeda, user memilih satuan dulu.
- Judul memuat temuan, bukan topik; subjudul memuat periode, platform, dan jumlah sampel (n).
- Tampilkan kesegaran data dan peringatan kalau sampel kurang dari 5 listing.
- Produk kita selalu berwarna accent, kompetitor abu atau warna kategori yang tetap sepanjang aplikasi.
- Setiap chart punya tombol "Lihat data" (tabel di bawahnya), unduh PNG, dan unduh CSV dari data yang sama.
- Empty state dan error state dijelaskan dengan bahasa awam, bukan pesan teknis.
- Angka estimasi (omzet, pangsa, laju jual) selalu diberi label "estimasi" dan tooltip cara hitung.

## 5. Tabel, drill-down, dan halaman detail

Tim sales perlu turun dari ringkasan ke tabel, lalu ke detail satu produk atau toko, tanpa kehilangan filter yang sedang dipakai. Empat halaman detail di bawah melengkapi halaman yang sudah ada.

### 5.1 Kolom tabel pasar

| Kolom | Isi | Default |
| --- | --- | --- |
| Produk | Nama, merek, ukuran/varian terdeteksi | Ya |
| Platform | Tokopedia, Shopee, dst. | Ya |
| Harga | Harga bayar, harga coret | Ya |
| Harga per satuan | Rp per 100 g, liter, kg, atau pcs | Ya |
| Selisih vs median | Persen terhadap median hasil yang difilter | Ya |
| Diskon | Persen dan label promo | Ya |
| Terjual | Angka, tanda "estimasi" bila dibulatkan | Ya |
| Rating | Bintang dan jumlah ulasan | Ya |
| Toko | Nama dan jenis (official, mall, biasa) | Ya |
| Lokasi | Kota toko | Ya |
| Stok | Tersedia, habis, tidak diketahui | Opsional |
| Perubahan 7 hari | Persen dan arah | Opsional |
| Pertama terlihat | Tanggal listing pertama ditemukan | Opsional |
| Kualitas data | Skor kelengkapan field | Opsional |
| Aksi | Lihat di marketplace, pantau, bandingkan, tandai kompetitor | Ya |

Fitur tabel: kolom bisa dipilih dan diurutkan, header tetap saat gulir, pencarian dalam hasil, filter ganda (platform, rentang harga, lokasi, jenis toko, rating minimum, stok), pilih banyak baris untuk "tambah ke pantauan" atau "bandingkan", simpan tampilan, dan ekspor yang mengikuti filter aktif.

### 5.2 Halaman detail

| Halaman | Tujuan | Isi utama | Aksi |
| --- | --- | --- | --- |
| Detail produk | Melihat satu listing secara mendalam | Harga sekarang dan perubahan, chart riwayat harga dan terjual (C4, C14), statistik 30 hari (min, maks, rata-rata), produk serupa, catatan sales | Pantau, bandingkan, tandai, ekspor |
| Profil toko | Menilai kekuatan satu kompetitor | Jumlah produk yang dipantau, median selisih harga terhadap kita, tren harga rata-rata, frekuensi promo (C9), stok habis (C10), produk terlaris | Tandai kompetitor, atur alert toko |
| Bandingkan | Menaruh 2-4 produk berdampingan | Tabel atribut sejajar, chart tren overlay dalam satu satuan, selisih harga per satuan | Simpan perbandingan, ekspor |
| Riset Pasar | Membuka ulang pencarian keyword | Daftar pencarian tersimpan, hasil, tanggal, jumlah listing; bandingkan dua pencarian (kemarin vs hari ini) | Ulangi, jadwalkan, ekspor |

### 5.3 Aturan drill-down

- Klik batang, titik, atau baris selalu membuka detail yang relevan dan membawa filter aktif.
- Breadcrumb menampilkan jalur (Ringkasan > Minyak goreng > Toko X) dan filter bisa dihapus satu per satu lewat chip.
- Filter global (produk, periode, platform, satuan) berlaku di semua halaman sampai direset.

## 6. Data yang kurang

Ada tiga kekurangan: field marketplace yang belum diambil atau belum konsisten, data milik tim sales sendiri yang belum ada di sistem (terutama produk kita), dan metrik turunan yang belum dihitung. Tanpa data "produk kita", chart posisi harga tidak bisa dibuat.

### 6.1 Field marketplace

Status dibaca dari screenshot; field yang tidak tampak diberi "belum terlihat" dan perlu dicek ke database. Prioritas: P0 wajib sebelum chart dibangun, P1 untuk rilis berikutnya, P2 tahap 2.

| Field | Status sekarang | Dipakai untuk | Prioritas |
| --- | --- | --- | --- |
| ID produk dan ID toko di platform | Belum terlihat | Deduplikasi, deteksi listing baru, riwayat per listing | P0 |
| Ukuran terstruktur (isi bersih, satuan, jumlah pack) | Belum: semua tampil "/PCS" di mode keyword | Harga per satuan yang adil | P0 |
| Total terjual sebagai angka | Sebagian; "0 terjual" di mode URL | Penjualan, laju jual, pangsa | P0 |
| Jumlah ulasan | Belum terlihat (hanya bintang) | Menilai keandalan rating | P0 |
| Harga coret dan persen diskon | Ada di PRD, belum tampil | Analisis promo | P1 |
| Jenis toko (official, mall, biasa) | Belum terlihat | Segmentasi kompetitor | P1 |
| Lokasi toko | Sebagian; ada yang "-" | Sebaran wilayah | P1 |
| Status stok | Belum terlihat | Peluang stok habis | P1 |
| Kategori (breadcrumb) | Belum terlihat | Segmentasi pasar | P1 |
| Label promo dan periodenya | Belum | Pola promo kompetitor | P1 |
| Peringkat di hasil pencarian dan penanda iklan | Belum | Visibilitas, strategi iklan | P2 |
| Atribut/spesifikasi (komposisi, kemasan, sertifikasi) | Belum | Membandingkan produk setara | P2 |
| Pengiriman (gratis ongkir, kota asal) | Belum | Daya saing total biaya | P2 |
| Profil toko (rating, pengikut, lama bergabung, respons) | Belum | Kekuatan kompetitor | P2 |
| URL gambar utama | Belum | Tampilan tabel dan kartu | P2 |
| Distribusi bintang 1-5 | Belum | Kepuasan pembeli | P2 |

### 6.2 Data dari tim sales (input internal)

| Data | Sumber | Dipakai untuk |
| --- | --- | --- |
| Daftar produk kita (SKU, nama, ukuran, kategori) dan harga jual per platform | Impor CSV atau API ERP | Posisi harga, selisih vs kompetitor |
| Padanan produk (listing marketplace mana yang setara SKU kita) | Manual, dibantu saran otomatis berdasarkan nama dan ukuran | Membandingkan secara adil |
| Toko yang ditandai sebagai kompetitor | Dipilih dari tabel pasar | Profil kompetitor, alert toko |
| Ambang alert (misal harga kompetitor turun lebih dari 5%) | Pengaturan per user | Alert dan ringkasan harian |
| Harga modal dan margin minimum (opsional, sensitif) | Input atau ERP | Batas bawah pada rekomendasi harga |
| Wilayah dan segmen target | Pengaturan | Filter default |
| Catatan dan tag pada produk atau toko | Input sales | Konteks kerja, laporan |

### 6.3 Metrik turunan

| Metrik | Cara hitung | Catatan |
| --- | --- | --- |
| Harga per satuan | harga bayar / (isi bersih × jumlah pack) | Wajib dinormalisasi dulu |
| Median, P25, P75 harga | Dari listing terdedup pada filter aktif | Tampilkan n |
| Selisih vs median | (harga - median) / median | Dalam persen |
| Posisi harga (persentil) | Porsi listing yang lebih murah dari harga kita | 0% = termurah |
| Perubahan harga | (harga sekarang - harga n hari lalu) / harga n hari lalu | 24 jam, 7 hari, 30 hari |
| Laju jual harian | selisih total terjual / selisih hari | Estimasi, terdampak pembulatan |
| Estimasi omzet harian | laju jual × harga | Estimasi kasar, jangan disebut omzet pasti |
| Pangsa listing dan pangsa terjual | porsi toko atau merek dari total | Pangsa terjual berupa estimasi |
| Frekuensi promo | hari berdiskon / hari diamati | Per toko |
| Kedalaman diskon | rata-rata persen diskon pada hari promo | Per toko |
| Durasi stok habis | jumlah hari berstatus stok habis | Butuh scrape harian |
| Indeks harga | median hari ini / median hari dasar × 100 | Basis 100 |
| Skor kelengkapan data | field terisi / field target | Per listing dan per pencarian |

### 6.4 Tabel database tambahan

PRD 02 saat ini menyimpan semua hasil di `scrape_results` dengan satu produk per watch item. Untuk analisis kompetitor, struktur perlu dipecah.

| Tabel | Isi | Alasan |
| --- | --- | --- |
| `listings` | Satu baris per produk di platform: ID produk, ID toko, nama, merek, kategori, ukuran terstruktur, `first_seen_at`, `last_seen_at` | Identitas stabil untuk dedup dan listing baru |
| `listing_snapshots` | Deret waktu per listing: harga, harga coret, diskon, terjual, rating, ulasan, stok, label promo, `scraped_at` | Riwayat tanpa menimpa data |
| `shops` | Profil toko: nama, lokasi, jenis, rating, pengikut | Profil kompetitor |
| `research_runs` dan `research_run_items` | Pencarian keyword tersimpan beserta konfigurasi filter, status, jadwal ulang, daftar listing, dan peringkatnya | Riset yang bisa dibuka ulang dan dibandingkan |
| `own_products` dan `product_mappings` | SKU kita dan padanannya ke listing | Posisi harga |
| `tracked_competitors` | Toko yang ditandai per user | Alert dan profil |
| `alert_rules` dan `alert_events` | Aturan dan kejadian alert | Notifikasi dan ringkasan harian |
| `saved_views`, `notes`, `reports` | Tampilan tersimpan, catatan, laporan terjadwal | Alur kerja sales |
| `unit_rules` | Kamus satuan dan aturan sachet, bundle, pack | Normalisasi yang konsisten |
| `benchmarks` | Harga acuan PIHPS per komoditas dan wilayah | Chart C15 |

### 6.5 Prasyarat kualitas data

- Kunci dedup = ID produk platform + varian; listing yang sama tidak boleh dihitung dua kali.
- Pisahkan nilai kosong dari nol: "tidak tersedia" tidak sama dengan "0 terjual".
- Sachet, bundle, dan paket multi-pack diberi penanda dan bisa dikecualikan dari perbandingan per satuan.
- Outlier ditandai (misal di luar 1,5 × IQR) dan dapat disembunyikan, tidak dihapus.
- Hasil pencarian keyword adalah 500 listing teratas menurut urutan platform, bukan seluruh pasar; tampilkan catatan ini di hasil.
- Rating tanpa jumlah ulasan ditampilkan pudar dan tidak dipakai di zona "celah".
- Setiap angka di chart bisa ditelusuri ke listing dan waktu pengambilannya.

## 7. Fitur kerja tim sales dan aturan UI/UX

Dashboard dipakai tim sales setiap pagi, jadi alurnya harus menjawab "apa yang berubah dan apa yang saya lakukan" dalam beberapa detik, bukan hanya menampilkan grafik.

### 7.1 Fitur kerja

| Fitur | Fungsi | Tahap |
| --- | --- | --- |
| Alert harga | Notifikasi bila kompetitor turun melebihi ambang, harga kita di atas median melebihi ambang, stok kompetitor habis, atau ada listing dan toko baru | PoC (dashboard), tahap 2 (email, Telegram, WhatsApp) |
| Ringkasan harian | Pesan pagi setelah job selesai: perubahan penting, 5 aksi teratas | Tahap 2 |
| Aksi hari ini | Daftar prioritas di Ringkasan Sales dengan alasan tiap item | PoC |
| Tampilan tersimpan | Menyimpan kombinasi filter dan kolom, misal "Minyak 2 L Jawa Timur" | PoC |
| Catatan dan tag | Catatan pada produk atau toko, tag bebas | Tahap 2 |
| Laporan terjadwal | Ekspor mingguan XLSX atau PDF ke email | Tahap 2 |
| Tautan bagikan | Tampilan read-only untuk atasan atau klien | Tahap 2 |
| Rekomendasi harga | Saran harga berdasarkan aturan yang tertulis (misal "sejajar median, tidak di bawah margin minimum"), bukan kotak hitam | Tahap 2 |
| Peran | Sales (data sendiri), Manajer Sales (seluruh tim), Admin | PoC |

### 7.2 Aturan UI/UX

- **Atas lipatan:** Ringkasan Sales menampilkan KPI, perubahan terbesar, dan alert dalam satu layar tanpa gulir pada laptop 1280 px.
- **Bahasa:** Bahasa Indonesia sederhana; istilah teknis (scraping, adapter, job) tidak muncul di antarmuka sales. Setiap metrik punya ikon info berisi definisi dan cara hitung.
- **Format angka:** Rupiah dengan titik pemisah ribuan, satuan selalu disebut (Rp/liter), angka berfont monospace agar sejajar.
- **Kesegaran dan kualitas data:** Header menampilkan waktu pembaruan terakhir; tabel dan chart menampilkan jumlah sampel dan badge kelengkapan data.
- **Filter global:** Satu bar tetap di atas (produk, periode, platform, satuan, wilayah) berisi chip yang bisa dihapus satu per satuan.
- **State lengkap:** Loading berupa skeleton, riset panjang menampilkan progres (misal 240 dari 500), kosong memberi langkah berikutnya, error menjelaskan penyebab dan solusi, data sebagian diberi peringatan.
- **Warna bermakna:** Produk kita accent, kompetitor abu atau warna kategori tetap; naik dan turun selalu disertai ikon panah, tidak bergantung warna saja.
- **Aksesibilitas:** Kontras teks minimal 4,5:1, navigasi keyboard, label sumbu dan satuan terbaca.
- **Responsif:** Tabel bergulir horizontal di ponsel, KPI menjadi kartu bertumpuk, tooltip chart dibuka dengan ketukan.
- **Performa:** Tabel 500 baris memakai virtual scroll, agregasi dihitung di server, chart tampil kurang dari 1 detik pada data 500 listing.
- **Menu:** Sembunyikan item "Soon" untuk akun klien; "Export CSV" mengikuti halaman dan filter yang aktif.
- **Onboarding:** Tiga langkah di halaman pertama: unggah produk kita, tandai kompetitor, atur alert.

## 8. Prioritas pembangunan dan pertanyaan untuk tim sales

Bangun berurutan: bersihkan fondasi data dulu, baru Ringkasan Sales dan data produk kita, lalu tren dan kompetitor. Ukuran memakai S (kecil), M (sedang), L (besar).

1. **Tahap 0, bersihkan fondasi (M):** deduplikasi, normalisasi satuan di semua halaman, field P0 (ID produk, ukuran terstruktur, terjual sebagai angka, jumlah ulasan), unique constraint watch item, hapus data uji dan tombol Cookie Shopee, perbaiki dua chart yang ada. Selesai bila tidak ada baris duplikat dan setiap chart memakai satu satuan.
2. **Tahap 1, Ringkasan Sales dan produk kita (L):** tabel `own_products` dan impor CSV, `product_mappings`, KPI C1, chart C2, C3, C5, tabel pasar baru, dan Pencarian Keyword dengan filter serta Riset Pasar tersimpan (bagian 11). Selesai bila sales bisa melihat posisi harga produk kita terhadap pasar.
3. **Tahap 2, tren dan kompetitor (L):** scrape harian terjadwal, chart C4, C6, C7, C8, halaman detail produk dan profil toko, kompetitor yang ditandai, dan alert di dashboard. Selesai bila perubahan harga kompetitor muncul otomatis keesokan harinya.
4. **Tahap 3, lanjutan (L):** C9 sampai C15, ringkasan harian, laporan terjadwal, tautan bagikan, dan rekomendasi harga.

### Pertanyaan untuk tim sales

Jawaban ini menentukan chart mana yang benar-benar dipakai; tanyakan sebelum membangun Tahap 2.

- [ ] Siapa penggunanya (sales lapangan, manajer, tim marketplace) dan berapa orang?
- [ ] Keputusan apa yang diambil dengan data ini: harga jual, promo, restock, atau pemilihan supplier?
- [ ] Produk apa saja yang mereka jual (jumlah SKU) dan di platform mana?
- [ ] Siapa kompetitor yang sudah mereka ketahui?
- [ ] Seberapa sering data harus diperbarui; apakah harian cukup?
- [ ] Kapan dashboard dilihat (pagi, sebelum rapat) dan lewat kanal apa mereka mau diberi tahu (WA, email, Telegram)?
- [ ] Wilayah atau kota mana yang paling penting?
- [ ] Laporan seperti apa yang dipakai sekarang? Minta contoh file Excel atau PDF-nya.
- [ ] Apakah harga modal dan margin boleh masuk ke sistem?
- [ ] Tiga pertanyaan apa yang paling sering ditanyakan atasan tentang harga?
- [ ] Pernahkah keputusan tertunda karena data pasar tidak ada? Yang mana?

## 9. Desain visual chart

PRD saat ini hanya memuat satu line chart (PRD 07), palet warna dasar dan aturan kesegaran data (PRD 12); standar desain chart belum ada. Bagian ini menjadi "Chart Design System" yang ditempel ke PRD 12: tiap tipe chart punya aturan tetap untuk warna, label, ruang, dan interaksi, sehingga semua chart terlihat satu keluarga dan mudah dibaca.

### 9.1 Prinsip dasar

- **Satu chart, satu pesan.** Judul memuat temuan ("Harga kami 12% di atas median"), subjudul memuat periode, platform, satuan, dan jumlah sampel (n).
- **Label langsung.** Untuk 5 seri atau kurang, nama ditulis di ujung garis atau batang, bukan di legenda terpisah.
- **Sumbu jujur.** Bar chart selalu mulai dari nol; line chart boleh memotong sumbu Y tetapi harus ditandai; satu chart memakai satu satuan.
- **Maksimal 5 seri berwarna.** Sisanya abu-abu dan dikelompokkan sebagai "lainnya".
- **Kurangi hiasan.** Gridline tipis, tanpa 3D, tanpa bayangan, tanpa pie lebih dari 4 bagian.
- **Angka siap baca.** Rupiah dengan titik ribuan, singkat di sumbu (Rp 20 rb, Rp 1,2 jt), penuh di tooltip.
- **Anotasi pada kejadian penting.** Promo, lonjakan, dan stok habis ditandai langsung di chart.

### 9.2 Pilihan tipe chart per pertanyaan

| Pertanyaan | Pakai | Hindari |
| --- | --- | --- |
| Bagaimana harga berubah dari waktu ke waktu? | Line dengan band P25-P75 atau range min-maks | Area bertumpuk, pie |
| Siapa termurah atau termahal? | Bar horizontal berurut | Bar vertikal dengan label miring |
| Bagaimana sebaran harga di pasar? | Histogram + box plot, atau strip plot | Rata-rata saja |
| Apakah harga berhubungan dengan penjualan atau rating? | Scatter atau bubble | Dua chart terpisah |
| Berapa porsi tiap toko atau merek? | Bar 100% bertumpuk atau treemap | Pie lebih dari 4 bagian |
| Siapa yang berubah paling besar? | Bar divergen, atau slopegraph untuk kemarin vs hari ini | Line untuk dua titik saja |
| Dari mana harga akhir terbentuk? | Waterfall (harga coret, diskon, voucher, harga bayar) | Tabel panjang |
| Kapan pola promo atau stok habis terjadi? | Heatmap atau kalender heatmap, timeline | Banyak line yang bertumpuk |
| Bagaimana kita dibanding kompetitor per ukuran? | Dumbbell (dua titik per baris) | Radar |
| Satu angka dengan arah? | Kartu KPI dengan sparkline | Gauge setengah lingkaran |

### 9.3 Palet dan makna warna

Warna dasar mengikuti PRD 12. Warna lain di bawah adalah usulan, dipilih agar tidak bentrok dengan warna status.

| Peran | Warna | Dipakai untuk |
| --- | --- | --- |
| Produk kita | Navy `#1e3a8a` | Selalu satu warna ini di semua chart |
| Kompetitor | Slate `#94a3b8` | Default; kompetitor yang ditandai memakai warna kategori |
| Tokopedia | Teal `#0d9488` | Pembeda platform |
| Shopee | Violet `#7c3aed` | Pembeda platform |
| Harga kompetitor turun (ancaman bagi sales) | Rose `#e11d48` + panah turun | Perubahan harga |
| Harga kompetitor naik (peluang) | Emerald `#059669` + panah naik | Perubahan harga |
| Peringatan, anomali | Amber `#d97706` | Outlier, data tidak lengkap |
| Data estimasi atau tidak lengkap | Warna asli, garis putus-putus atau opasitas 50% | Laju jual, pangsa |
| Data usang | Abu `#cbd5e1` + label "usang" | Lebih dari 48 jam |

Urutan warna kategori tetap di seluruh aplikasi. Arah naik dan turun selalu disertai ikon, tidak hanya warna, agar terbaca oleh pengguna buta warna. Arah "turun = ancaman" adalah sudut pandang sales; konfirmasi ke tim sales.

### 9.4 Tipografi dan tata letak

- Font Inter untuk teks; angka harga memakai font monospace agar sejajar (sesuai PRD 12).
- Judul 15 px/600, subjudul 12 px, label sumbu 11-12 px, tidak lebih kecil dari 11 px.
- Kartu chart putih, radius 12 px, padding 16-20 px, jarak antar kartu 16 px.
- Dua chart per baris di desktop, satu per baris di ponsel; chart utama selebar penuh.
- Tinggi standar 320 px; bar horizontal = 28 px × jumlah baris.
- Toolbar di pojok kanan atas kartu: rentang waktu, satuan, Lihat Data, Unduh PNG, Unduh CSV, layar penuh.

### 9.5 Tooltip dan interaksi

- Tooltip memuat: nama (toko atau produk), tanggal dan jam, nilai utama, selisih terhadap median, dan n listing.
- Hover menyorot satu seri dan meredupkan yang lain; line chart punya garis bidik vertikal.
- Klik batang, titik, atau baris membuka detail (toko, produk, atau listing).
- Seret pada sumbu waktu untuk memilih rentang; klik ganda untuk reset.
- Semua elemen interaktif bisa dijangkau lewat keyboard.

### 9.6 State pada chart

| State | Tampilan |
| --- | --- |
| Memuat | Skeleton berbentuk chart, bukan spinner kosong |
| Kosong | Ilustrasi sederhana + langkah berikut ("Jalankan scrape pertama") |
| Sampel kecil (kurang dari 5) | Peringatan "Data terlalu sedikit untuk disimpulkan" |
| Data usang | Label usang dan warna abu |
| Data tidak lengkap | Pola atau garis putus-putus dengan keterangan |
| Gagal memuat | Pesan penyebab dan tombol coba lagi |

### 9.7 Implementasi

- **Library:** Apache ECharts, karena mendukung heatmap, treemap, box plot, scatter, dan kalender heatmap dalam satu library; ApexCharts cukup bila hanya line dan bar. PRD 07 menyebut Chart.js atau ApexCharts, jadi perlu diputuskan.
- **Satu tema:** satu file `chart-theme` berisi warna, font, dan ukuran; semua chart membacanya.
- **Satu komponen:** komponen `chart` menerima kode chart (C1-C22), filter, dan data; kode chart menentukan tipe dan aturan.
- **Data siap pakai:** endpoint `/api/v1/charts/{kode}` mengembalikan struktur tetap hasil agregasi server, bukan baris mentah.
- **Data contoh:** tiap chart punya fixture data contoh untuk pengembangan, diberi label "data demo" bila tampil di aplikasi.
- **Uji tampilan:** screenshot tiap chart pada data contoh untuk mendeteksi perubahan tampilan yang tidak disengaja.

### 9.8 Chart tambahan agar lebih beragam

| Kode | Chart | Kegunaan |
| --- | --- | --- |
| C16 | Slopegraph | Harga kemarin ke hari ini per toko; yang naik dan turun terlihat dari kemiringan |
| C17 | Dumbbell | Harga kita vs median atau termurah kompetitor per ukuran/varian |
| C18 | Waterfall anatomi harga | Harga coret, potongan diskon, voucher, hingga harga bayar satu listing |
| C19 | Small multiples | Grid mini line chart, satu per toko, skala sumbu sama |
| C20 | Range harian | Batang min-maks dengan titik median per hari |
| C21 | Box plot per kelompok | Sebaran harga per platform atau per kota berdampingan |
| C22 | Kalender heatmap | Intensitas perubahan harga atau promo per hari dalam 90 hari |

## 10. Halaman detail Produk Pantauan

Klik satu baris di Produk Pantauan membuka halaman detail produk itu, tempat user menjalankan scrape, melihat data lengkap, dan membaca chart. PRD 06 saat ini hanya mendefinisikan daftar produk dan tombol scrape per baris, jadi halaman ini perlu ditambahkan sebagai spesifikasi baru.

### 10.1 Alur dan perilaku

- Seluruh baris bisa diklik dan membuka `/watch-items/{id}`; tombol Scrape dan Hapus di baris tetap bekerja sendiri tanpa membuka detail.
- Alamat halaman bisa dibagikan, dan tombol kembali memulihkan filter dan posisi daftar.
- Tombol "Scrape sekarang" di detail menampilkan progres; setelah selesai, KPI, chart, dan tabel diperbarui tanpa memuat ulang halaman.
- Cooldown 10 menit setelah scrape manual (sesuai PRD 06) ditampilkan sebagai hitung mundur di tombol.
- Lima tab: Ringkasan, Riwayat, Pembanding, Log, Pengaturan.

### 10.2 Tata letak tab Ringkasan

```text
+--------------------------------------------------------------------------------+
| Produk Pantauan > <nama produk>                                                |
| <nama produk>  [Tokopedia] [Aktif]   Toko: <nama> (<kota>)   [Buka di marketplace] |
| Diperbarui: <waktu> (badge kesegaran)      [Scrape sekarang] [Jeda] [Edit] [Hapus] |
+--------------------------------------------------------------------------------+
| KPI: [Harga sekarang + perubahan 24 jam] [Harga per satuan] [Min/Maks/Rata-rata 30 hari] |
|      [Terjual (estimasi)] [Rating + ulasan] [Stok]                              |
+--------------------------------------------------------------------------------+
| RIWAYAT HARGA (C4)                          rentang: [7][30][90][Semua]  overlay: [Median pasar][PIHPS] |
| line chart besar dengan anotasi promo dan lonjakan                             |
| LAJU TERJUAL HARIAN (C14), tinggi lebih kecil, sumbu waktu sama                |
+-----------------------------------------+--------------------------------------+
| ANATOMI HARGA (C18)                     | POSISI VS PEMBANDING (C2 atau C17)   |
| waterfall harga coret ke harga bayar    | peringkat harga per satuan di pasar  |
+-----------------------------------------+--------------------------------------+
| INFO LISTING: toko, lokasi, jenis toko, kategori, ukuran | CATATAN dan ALERT produk ini |
+--------------------------------------------------------------------------------+
| RIWAYAT SCRAPE TERAKHIR: waktu | harga | diskon | terjual | stok | status | snapshot |
+--------------------------------------------------------------------------------+
```

Tab lainnya:

| Tab | Isi |
| --- | --- |
| Riwayat | Tabel lengkap seluruh pengambilan dengan filter tanggal dan status, ekspor CSV, serta C20 dan C22 |
| Pembanding | Produk sejenis dari riset pasar terakhir atau padanan produk: tabel pasar, C3, C6, C17, dan tombol "Jalankan riset pasar untuk produk ini" |
| Log | Daftar job scrape (status, durasi, error) dan tautan snapshot mentah |
| Pengaturan | Label, satuan acuan, frekuensi, ambang alert, dan padanan ke produk kita |

### 10.3 Data dan endpoint

| Blok | Sumber data | Endpoint |
| --- | --- | --- |
| Header dan info listing | `watch_items` dan `listings` | `GET /api/v1/watch-items/{id}` |
| KPI dan statistik 30 hari | `listing_snapshots` terbaru dan agregat | `GET /api/v1/watch-items/{id}/summary` |
| Chart riwayat dan laju terjual | `listing_snapshots` per hari | `GET /api/v1/products/{id}/prices?days=` |
| Pembanding | `research_run_items` atau `product_mappings` | `GET /api/v1/watch-items/{id}/comparables` |
| Log dan snapshot | `scrape_jobs` dan `raw_snapshots` | `GET /api/v1/watch-items/{id}/jobs` |
| Scrape manual | Antrean job | `POST /api/v1/watch-items/{id}/run` |

### 10.4 Kriteria penerimaan

```gherkin
Scenario: Membuka detail dari daftar
  Given pengguna berada di halaman Produk Pantauan
  When pengguna mengklik baris "Minyak Goreng SunCo 2L"
  Then sistem membuka halaman detail produk tersebut
  And klik tombol Scrape atau Hapus di baris tidak membuka detail

Scenario: Scrape dari halaman detail
  Given pengguna berada di detail produk dan produk tidak sedang cooldown
  When pengguna menekan "Scrape sekarang"
  Then tombol menampilkan progres
  And setelah job sukses KPI, chart, dan tabel riwayat diperbarui tanpa memuat ulang
  And pesan sukses menyebut harga terbaru dan waktu pengambilan

Scenario: Scrape gagal
  Given job scrape berakhir dengan status FAILED
  Then halaman menampilkan penyebab dalam bahasa awam
  And tersedia tautan ke tab Log dan tombol coba lagi

Scenario: Produk baru belum punya riwayat
  Given produk baru belum pernah di-scrape
  Then chart menampilkan keadaan kosong dengan tombol "Scrape pertama"
  And KPI menampilkan "belum ada data", bukan nol
```

### 10.5 Prasyarat

- **Hapus duplikat dulu.** Daftar sekarang berisi 12 baris yang sebagian besar adalah Bimoli dan SunCo yang sama; tanpa unique constraint, halaman detail untuk produk yang sama terbuka berulang dan riwayatnya terpecah.
- **Butuh lebih dari satu titik data.** Chart riwayat baru bermakna setelah scrape harian berjalan; "Auto-Scrape Jam 06:00" masih berlabel Soon dan sebaiknya naik prioritas.
- **Data demo harus berlabel.** Untuk memeriksa tampilan chart, boleh memakai data contoh, tetapi diberi label "data demo" dan tidak dicampur dengan data nyata atau ditampilkan ke klien sebagai hasil scraping.

## 11. Halaman Pencarian Keyword (Scraping Komparasi Pasar)

Form sekarang hanya punya kata kunci, platform, dan jumlah data; tim sales perlu filter sebelum scraping agar hasil relevan, dan pengaturan riset agar hasilnya tersimpan dan bisa diulang. Di menu baru (bagian 3) halaman ini bernama "Pencarian Keyword".

### 11.1 Kekurangan form saat ini

| Elemen sekarang | Masalah | Perbaikan |
| --- | --- | --- |
| Satu kolom kata kunci | Tidak bisa mewajibkan atau mengecualikan kata, sehingga hasil bercampur (sachet, bundle, aksesoris) | Tambah "kata wajib" dan "kecualikan kata" |
| Saran cepat (Telur Ayam, Beras 5kg, charger xiaomi) | Contoh tidak sejalan dengan fokus bahan pokok | Saran dari riwayat pencarian dan produk kita |
| Platform: Tokopedia dicentang, Shopee tidak bisa dipakai | Shopee standby, tombol "Set Cookie Shopee" masih tampil | Nonaktifkan Shopee dengan keterangan; hapus tombol cookie (akses di balik login, bertentangan dengan `rules.md`) |
| Jumlah data: satu dropdown (30 standar) | Tidak dijelaskan data diambil berdasarkan urutan apa; tidak ada estimasi waktu | Jelaskan urutan, tampilkan estimasi waktu dan sisa kuota |
| Tidak ada filter apa pun | Hasil 500 listing berisi barang tidak relevan | Filter pra-scraping (11.2) dan pasca-scraping (11.5) |
| Tidak ada nama atau penyimpanan riset | Hasil hilang setelah halaman ditutup | Simpan otomatis sebagai Riset Pasar |
| Tombol Mulai langsung berjalan | Tidak ada ringkasan konfigurasi dan tidak bisa dibatalkan | Pratinjau konfigurasi, progres, dan tombol batal |

### 11.2 Filter sebelum scraping

Filter dikirim lewat parameter pencarian publik marketplace bila platform mendukungnya; bila tidak, diterapkan setelah data diambil. Dukungan tiap filter per platform perlu diuji sebelum dijanjikan.

| Filter | Input | Fungsi |
| --- | --- | --- |
| Kata kunci utama | Teks, wajib | Produk yang dicari |
| Kata wajib | Chip (misal "2 liter", "pouch") | Judul listing harus memuat kata ini |
| Kecualikan kata | Chip (misal "sachet", "paket", "bundle", "aksesoris"), dengan saran bawaan per kategori | Membuang listing tidak relevan |
| Ukuran target | Angka + satuan (2 L, 1 kg, 100 g) dan toleransi | Hanya ukuran setara dan dasar harga per satuan |
| Rentang harga | Min dan maks (Rp) | Membuang harga tidak wajar |
| Lokasi toko | Pilih provinsi atau kota, bisa banyak | Fokus wilayah |
| Jenis toko | Official/mall, power merchant, biasa | Segmentasi kompetitor |
| Rating dan ulasan minimum | Rating (misal 4 ke atas) dan jumlah ulasan | Menghindari toko baru atau tidak terpercaya |
| Merek | Chip, opsional | Fokus ke merek tertentu |
| Hanya diskon | Toggle | Memantau promo |
| Hanya stok tersedia | Toggle | Pasar yang benar-benar bisa dibeli |
| Gratis ongkir | Toggle (tahap 2) | Daya saing biaya total |
| Kondisi | Baru atau bekas (tahap 2) | Relevan untuk elektronik |
| Urutan pengambilan | Relevansi, terlaris, harga terendah, harga tertinggi | Menentukan 500 listing mana yang terambil |
| Jumlah data | 10, 30, 100, 250, 500 | Kedalaman riset |
| Platform | Pilihan ganda dengan status (live, standby) | Sumber data |

Urutan pengambilan memengaruhi hasil: mengambil 500 listing "terlaris" memberi gambaran berbeda dari "harga terendah". Setiap riset menampilkan urutan yang dipakai di ringkasannya.

### 11.3 Pengaturan riset

| Pengaturan | Isi |
| --- | --- |
| Nama riset | Otomatis dari kata kunci + tanggal, bisa diubah |
| Tag | Bebas, misal "minyak", "kuartal 4" |
| Bandingkan dengan produk kita | Pilih SKU kita agar posisi harga dihitung di hasil |
| Ulangi | Sekali, harian, atau mingguan, dengan jam pengambilan |
| Notifikasi | Beri tahu saat selesai atau gagal |
| Preset pencarian | Simpan kombinasi filter, misal "Minyak 2 L Jawa Timur" |
| Kuota | Tampilkan sisa riset dan jumlah data hari ini sebelum mulai |

### 11.4 Alur dan status

1. User mengisi form; panel ringkasan di sisi kanan menampilkan konfigurasi, estimasi waktu, dan sisa kuota.
2. Tombol "Mulai riset" membuat job di antrean, bukan berjalan di dalam permintaan web.
3. Halaman menampilkan progres: halaman pencarian yang diproses, listing terkumpul, duplikat dibuang, dan yang tidak lolos filter.
4. User boleh meninggalkan halaman; notifikasi muncul saat selesai.
5. Hasil tersimpan sebagai Riset Pasar dan bisa dibuka ulang atau dibandingkan dengan riset sebelumnya.

Status riset: Antre, Berjalan, Selesai, Sebagian (sebagian halaman gagal), Gagal, Dibatalkan. Tombol batal tersedia selama Antre dan Berjalan, dan hasil yang sudah terkumpul pada status Sebagian tetap disimpan.

### 11.5 Hasil riset

- **Kartu ringkasan:** listing mentah, setelah deduplikasi, setelah filter, termurah, median, dan tertinggi per satuan.
- **Chart bawaan:** C3 distribusi harga, C2 peringkat, C6 harga vs penjualan, C7 pangsa toko, C8 sebaran lokasi, dan C13 perbandingan platform.
- **Tabel pasar:** kolom pada 5.1, dengan filter pasca-scraping: sembunyikan sachet dan bundle, sembunyikan outlier, hanya toko resmi, rentang harga per satuan, dan pengelompokan merek.
- **Aksi massal:** pilih beberapa baris lalu "tambah ke Produk Pantauan" atau "bandingkan"; setiap listing membuka halaman detail (bagian 10).
- **Catatan metode:** hasil adalah sejumlah listing menurut urutan pengambilan yang dipilih, bukan seluruh pasar; catatan ini tampil di atas hasil.
- **Ekspor:** CSV mengikuti filter yang aktif dan menyertakan konfigurasi riset di lembar atau baris awal.

### 11.6 Tata letak

```text
+--------------------------------------------------------------------------------+
| Pencarian Keyword                                       Sisa kuota: <angka>    |
+------------------------------------------------+-------------------------------+
| KATA KUNCI  [ .............................. ] | RINGKASAN KONFIGURASI         |
| Kata wajib [chip][chip]   Kecualikan [chip][chip] | kata kunci, filter aktif   |
| Saran: dari riwayat dan produk kita            | platform, urutan, jumlah      |
|                                                | estimasi waktu                |
| PLATFORM  [x] Tokopedia  [ ] Shopee (standby)  |                               |
| FILTER   ukuran | harga | lokasi | jenis toko    | [Mulai riset]                 |
|          rating | merek | diskon | stok          | [Simpan sebagai preset]       |
| URUTAN [Relevansi v]   JUMLAH DATA [100 v]     |                               |
| PENGATURAN  nama | tag | bandingkan SKU kita | ulangi |                          |
+------------------------------------------------+-------------------------------+
| RIWAYAT RISET: nama | kata kunci | tanggal | listing | status | [Buka][Ulangi]   |
+--------------------------------------------------------------------------------+
```

### 11.7 Kriteria penerimaan

```gherkin
Scenario: Filter diterapkan pada riset
  Given pengguna mengisi kata kunci "minyak goreng", kata wajib "2 liter", dan mengecualikan "sachet"
  When pengguna menekan "Mulai riset"
  Then tidak ada listing berjudul sachet atau tanpa "2 liter" pada hasil
  And ringkasan menampilkan jumlah listing yang dibuang oleh filter

Scenario: Riset berjalan sebagai job
  Given riset 100 listing sedang berjalan
  When pengguna menutup halaman
  Then job tetap berjalan dan hasil muncul di Riwayat Riset saat selesai

Scenario: Riset sebagian
  Given sebagian halaman pencarian gagal diambil
  Then status menjadi "Sebagian" dan listing yang sudah terkumpul tetap bisa dibuka

Scenario: Menambah listing ke pantauan
  Given hasil riset ditampilkan
  When pengguna memilih 5 baris dan menekan "Tambah ke Produk Pantauan"
  Then 5 produk pantauan dibuat tanpa duplikat dari yang sudah ada
```

### 11.8 Payload API

`POST /api/v1/research-runs` membuat riset baru; `GET /api/v1/research-runs/{id}` mengembalikan status dan progres; `GET /api/v1/research-runs/{id}/items` mengembalikan listing dengan filter pasca-scraping; `POST /api/v1/research-runs/{id}/cancel` membatalkan; `POST /api/v1/research-runs/{id}/watch-items` menambah listing terpilih ke pantauan.

```json
{
  "keyword": "minyak goreng",
  "must_include": ["2 liter"],
  "exclude": ["sachet", "paket", "bundle"],
  "platforms": ["tokopedia"],
  "target_size": { "value": 2, "unit": "LITER", "tolerance_pct": 10 },
  "price_min": 20000,
  "price_max": 60000,
  "locations": ["Jawa Timur"],
  "shop_types": ["OFFICIAL", "POWER_MERCHANT"],
  "rating_min": 4.5,
  "review_min": 10,
  "only_discount": false,
  "only_in_stock": true,
  "sort": "RELEVANCE",
  "limit": 100,
  "name": "Minyak 2L Jatim",
  "tags": ["minyak"],
  "compare_own_product_id": null,
  "schedule": { "frequency": "DAILY", "time": "06:00" }
}
```

### 11.9 Catatan teknis dan kepatuhan

- Filter tidak identik di semua platform; simpan konfigurasi lengkap di `research_runs.filters` dan catat filter mana yang dijalankan di platform dan mana yang diterapkan sesudah pengambilan.
- Jika filter diterapkan setelah pengambilan, jumlah yang diminta perlu lebih besar agar hasil akhir cukup; tampilkan jumlah akhir, bukan hanya jumlah target.
- Tetap berlaku jeda acak antar permintaan dan batas per user (kuota riset per hari: \[isi\]); riset berulang tidak boleh melebihi batas tersebut.
- Hanya halaman publik; tombol "Set Cookie Shopee" dihapus. Shopee tetap standby sampai ada jalur resmi atau dinyatakan tidak didukung di PoC.
- Simpan HTML atau JSON mentah per halaman pencarian agar parser dapat diperbaiki tanpa scrape ulang.
