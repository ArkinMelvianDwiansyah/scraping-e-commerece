# PRD 09: Spesifikasi RESTful API & Integrasi ERP

**Kode Dokumen:** APS-PRD-09  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Lead API Architect & ERP Specialist

---

## Ringkasan Eksekutif
Dokumen ini merupakan kontrak resmi antarmuka pemrograman aplikasi (**RESTful API v1**) untuk sistem APS. Modul ini dirancang secara khusus untuk memenuhi kebutuhan integrasi mesin-ke-mesin (*M2M*) dengan sistem **ERP Jalanin Web** (dan sistem internal klien lainnya). Seluruh endpoint menggunakan standar JSON, diamankan melalui header token kriptografis, dilengkapi paginasi cursor yang stabil, serta memiliki penanganan error yang tegas dan informatif.

---

## 1. Standar Desain & Protokol Umum

- **Base URL:** `https://aps.jalaninweb.com/api/v1` (Staging: `https://staging-aps.jalaninweb.com/api/v1`)
- **Protokol:** Wajib HTTPS (TLS 1.3). Panggilan HTTP biasa otomatis dialihkan (301 Redirect).
- **Autentikasi:** Token API Key disematkan pada header HTTP:  
  `X-API-Key: aps_live_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
- **Rate Limit:** 60 request per menit per API Key (HTTP 429 jika melanggar).
- **Format Envelope Respon:**
  ```json
  {
    "status": "success",
    "data": {},
    "meta": {},
    "errors": []
  }
  ```

---

## 2. Katalog Endpoint Lengkap

### 2.1 `GET /api/v1/watch-items`
Mengambil daftar seluruh produk pantauan milik pengguna/perusahaan.

#### Query Parameters
- `marketplace` *(optional)*: Filter berdasarkan slug (contoh: `tokopedia`, `shopee`).
- `is_active` *(optional)*: Boolean `true` atau `false`.
- `limit` *(optional)*: Integer (default 20, max 100).
- `cursor` *(optional)*: String penunjuk halaman berikutnya.

#### Contoh Respon Sukses (HTTP 200 OK)
```json
{
  "status": "success",
  "data": [
    {
      "id": "e6a1b2c3-d4e5-4f6a-8b9c-0d1e2f3a4b5c",
      "label": "Minyak Goreng Sania 2L",
      "marketplace": {
        "name": "Tokopedia",
        "slug": "tokopedia"
      },
      "unit_category": "LITER",
      "unit_quantity": 2.00,
      "frequency": "DAILY",
      "is_active": true,
      "latest_price": {
        "price": 34500.00,
        "original_price": 38000.00,
        "discount_pct": 9.21,
        "unit_price": 17250.00,
        "currency": "IDR",
        "units_sold": 12450,
        "rating": 4.90,
        "wholesale_tiers": [
          {"min_qty": 10, "unit_price": 33800.00},
          {"min_qty": 50, "unit_price": 33000.00}
        ],
        "store": {
          "name": "Sania Official Store",
          "city": "Jakarta Barat",
          "tier": "Official Store"
        },
        "stock_status": "IN_STOCK",
        "scraped_at": "2026-11-20T06:05:11Z"
      },
      "created_at": "2026-11-15T10:00:00Z"
    }
  ],
  "meta": {
    "total_count": 1,
    "limit": 20,
    "next_cursor": null
  },
  "errors": []
}
```

---

### 2.2 `GET /api/v1/watch-items/{id}/prices`
Mengambil data harga terkini beserta deret waktu riwayat harga untuk 1 produk.

#### Query Parameters
- `days` *(optional)*: Jumlah hari riwayat (default 30, max 365).
- `include_anomalies` *(optional)*: Boolean (default `false`).

#### Contoh Respon Sukses (HTTP 200 OK)
```json
{
  "status": "success",
  "data": {
    "product_id": "e6a1b2c3-d4e5-4f6a-8b9c-0d1e2f3a4b5c",
    "label": "Minyak Goreng Sania 2L",
    "current_price": {
      "price": 34500.00,
      "original_price": 38000.00,
      "discount_pct": 9.21,
      "unit_price": 17250.00,
      "store_name": "Sania Official Store",
      "store_location": "Jakarta Barat",
      "stock_status": "IN_STOCK",
      "scraped_at": "2026-11-20T06:05:11Z"
    },
    "history": [
      { "date": "2026-11-18", "price": 34000.00, "unit_price": 17000.00 },
      { "date": "2026-11-19", "price": 34000.00, "unit_price": 17000.00 },
      { "date": "2026-11-20", "price": 34500.00, "unit_price": 17250.00 }
    ]
  },
  "meta": {
    "days_requested": 3,
    "data_points": 3
  },
  "errors": []
}
```

---

### 2.3 `GET /api/v1/results`
Menarik seluruh hasil scraping terbaru lintas produk (Sangat cocok untuk penarikan batch rutin oleh ERP Jalanin Web setiap subuh).

#### Query Parameters
- `date` *(optional)*: Format `YYYY-MM-DD` (default hari ini).
- `marketplace` *(optional)*: Filter platform.

---

### 2.4 `POST /api/v1/watch-items`
Mendaftarkan produk pantauan baru secara terprogram via API.

#### Request Body (JSON)
```json
{
  "marketplace_slug": "tokopedia",
  "label": "Beras Premium Ramos 5 Kg",
  "input_type": "URL",
  "keyword_or_url": "https://www.tokopedia.com/toko-sembako/beras-ramos-5kg",
  "unit_category": "KG",
  "unit_quantity": 5.00,
  "frequency": "DAILY"
}
```

#### Respon Sukses (HTTP 201 Created)
```json
{
  "status": "success",
  "data": {
    "id": "7c2f8e1a-3d5b-4a7e-9f0a-1b2c3d4e5f6a",
    "label": "Beras Premium Ramos 5 Kg",
    "is_active": true,
    "status": "INITIAL_SCRAPE_SCHEDULED"
  },
  "meta": {},
  "errors": []
}
```

---

### 2.5 `POST /api/v1/jobs/run`
Memicu eksekusi scraping instan untuk satu produk tertentu.

#### Request Body
```json
{
  "watch_item_id": "7c2f8e1a-3d5b-4a7e-9f0a-1b2c3d4e5f6a"
}
```

#### Respon Sukses (HTTP 202 Accepted)
```json
{
  "status": "success",
  "data": {
    "job_id": "a1b2c3d4-e5f6-7a8b-9c0d-1e2f3a4b5c6d",
    "status": "PENDING",
    "message": "Job scraping telah masuk antrean pemrosesan"
  },
  "meta": {},
  "errors": []
}
```

---

## 3. Format & Kode Error Standar

Jika terjadi kegagalan request, API selalu mengembalikan format error standar:

```json
{
  "status": "error",
  "data": null,
  "meta": {},
  "errors": [
    {
      "code": "ERR_INVALID_DOMAIN",
      "message": "URL produk harus berasal dari platform yang didukung (Tokopedia / Shopee)",
      "field": "keyword_or_url"
    }
  ]
}
```

| HTTP Status | Kode Error Internal | Keterangan |
|:---:|---|---|
| **400** | `ERR_BAD_REQUEST` | Format JSON request tidak valid atau syntax rusak. |
| **401** | `ERR_UNAUTHORIZED` | Header `X-API-Key` tidak ditemukan atau tidak valid. |
| **403** | `ERR_FORBIDDEN_QUOTA` | Kuota produk pantauan akun telah habis. |
| **404** | `ERR_NOT_FOUND` | Resource produk atau data harga tidak ditemukan. |
| **422** | `ERR_VALIDATION_FAILED`| Data input gagal validasi logika bisnis. |
| **429** | `ERR_RATE_LIMITED` | Melebihi ambang batas 60 request/menit. |
| **500** | `ERR_INTERNAL_SERVER` | Terjadi kendala internal pada server. |

---

## 4. Skenario Pengujian (QA Test Cases)
- **TC-API-01:** Request ke endpoint API tanpa `X-API-Key` wajib menghasilkan HTTP 401 dan pesan JSON yang tepat.
- **TC-API-02:** Penarikan data `GET /api/v1/watch-items/{id}/prices` menghasilkan struktur data harga dan riwayat yang valid dan dapat di-parse oleh library JSON standar Python/PHP/Java.
- **TC-API-03:** Uji beban (load testing) 65 request berturut-turut dalam 1 menit: Request ke-61 wajib menerima respon HTTP 429.

---

## 5. Pertanyaan Terbuka Dokumen 09
- [ ] Apakah sistem ERP Jalanin Web membutuhkan notifikasi aktif berbasis Webhook (Push API) ketika job scraping harian selesai? *(Catatan: Disediakan pada Fase 2)*.
