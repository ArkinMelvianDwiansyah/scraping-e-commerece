# PRD 13: Strategi Pengujian Kualitas, QA & Fixtures

**Kode Dokumen:** APS-PRD-13  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Lead Quality Assurance & Test Engineer

---

## Ringkasan Eksekutif
Dokumen ini menetapkan strategi jaminan mutu (*Quality Assurance*) untuk sistem APS. Mengingat scraper bergantung pada platform eksternal yang berada di luar kendali kita, strategi pengujian difokuskan pada **pengujian berbasis fixtures HTML nyata** (*HTML Mock Fixtures*) guna memverifikasi keakuratan parser tanpa membebani server target saat unit testing dijalankan. Dokumen ini merinci piramida pengujian, target cakupan (*coverage target*), serta kriteria formal *Definition of Done (DoD)*.

---

## 1. Piramida Pengujian (Test Pyramid)

```
        /\
       /E2E\      5%  - Uji End-to-End Alur Lengkap (Playwright Browser Test)
      /------\
     /  INT   \   25% - Uji Integrasi (API Endpoints, Redis Queue, PostgreSQL)
    /----------\
   /    UNIT    \  70% - Uji Unit Parser Fixtures, Validator, & Normalizer
  /--------------\
```

---

## 2. Pengujian Unit Parser Berbasis Fixtures (HTML Fixtures Strategy)

Untuk menjamin parser tidak rusak saat ada pembaruan kode internal:
1. **Penyimpanan Snapshot Nyata:**
   - Direktori `aps/scraper/fixtures/{marketplace_slug}/` menyimpan sampel file HTML asli dari halaman e-commerce.
   - Minimal 3 file fixture wajib per adapter:
     - `fixture_normal.html`: Produk standar dengan stok tersedia.
     - `fixture_discount.html`: Produk dengan harga coret dan diskon persentase.
     - `fixture_out_of_stock.html`: Produk yang tombol belinya tidak aktif.
2. **Eksekusi Pengujian Offline Cepat:**
   - Test suite membaca file HTML dari disk lokal (tanpa request jaringan eksternal).
   - Eksekusi 50 unit test memakan waktu < 2 detik via `pytest`.

```python
# Contoh Unit Test Parser Tokopedia (tests/test_tokopedia_adapter.py)
import pytest
from decimal import Decimal
from aps.scraper.adapters.tokopedia import TokopediaAdapter

def test_parse_tokopedia_discount_product():
    adapter = TokopediaAdapter(config={})
    with open("aps/scraper/fixtures/tokopedia/fixture_discount.html", "r", encoding="utf-8") as f:
        raw_html = f.read()
        
    result = adapter.parse(raw_html, "https://www.tokopedia.com/sample/product")
    
    assert result.product_name == "Minyak Goreng Bimoli Pouch 2 Liter"
    assert result.price_current == Decimal("34500.00")
    assert result.price_original == Decimal("38000.00")
    assert result.discount_pct == Decimal("9.21")
    assert result.stock_status == "IN_STOCK"
```

---

## 3. Target Cakupan Kode (Code Coverage Target)

| Modul Kode | Target Cakupan Baris (Coverage %) |
|---|:---:|
| **Scraper Parsers & Adapters** | ≥ 85% |
| **Data Validators & Normalizers** | 100% |
| **RESTful API Endpoints & Auth** | ≥ 80% |
| **Database Migrations & Models** | ≥ 75% |

---

## 4. Definisi Selesai (Definition of Done - DoD Checklist)

Sebelum sebuah modul atau fitur dinyatakan selesai secara formal:
- [ ] Seluruh kode ditulis dengan type hinting lengkap (Python 3.12 / PHP 8.3).
- [ ] Lulus pengujian unit otomatis (`pytest` / `phpunit`) dengan zero failure.
- [ ] Pengujian parser telah divalidasi terhadap minimal 3 file HTML fixtures nyata.
- [ ] Tidak ada kredensial atau rahasia yang tertanam di kode (*zero hardcoded secrets*).
- [ ] Dokumentasi endpoint API terkait telah diperbarui di file PRD.
- [ ] Teruji end-to-end: input produk -> scraping berhasil -> data muncul di tabel -> ditarik via API.

---

## 5. Matriks Skenario Uji Prioritas Tinggi

| ID Test | Kategori | Skenario Pengujian | Hasil yang Diharapkan | Prioritas |
|---|---|---|---|:---:|
| **TC-PRI-01** | Parser | Parse produk dengan format harga ribuan Indonesia (`Rp 1.250.000`) | Menghasilkan nilai desimal `1250000.00` | P0 |
| **TC-PRI-02** | Validation| Deteksi anomali saat harga turun 70% drastis | Menetapkan flag `is_anomalous = TRUE` | P0 |
| **TC-PRI-03** | Auth | Akses API dengan token yang salah / kedaluwarsa | Menghasilkan HTTP 401 Unauthorized | P0 |
| **TC-PRI-04** | Queue | Worker mengalami timeout 45 detik saat fetching | Job dihentikan rapi dan dijadwalkan ulang | P1 |

---

## 6. Pertanyaan Terbuka Dokumen 13
- [ ] Apakah diperlukan pembuatan pipeline monitoring otomatis yang mengecek keandalan selector parser setiap hari pada pukul 03:00 subuh? *(Rekomendasi: Ya, terapkan sebagai *Canary Test Job*)*.
