# PRD 02: Desain Skema Database & Retensi Data

**Kode Dokumen:** APS-PRD-02  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Senior Database Architect

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan skema basis data relasional **PostgreSQL 16** untuk sistem APS. Skema dirancang dengan prinsip normalisasi data relasional, integritas referensial yang ketat, keamanan multi-tenant, dan optimalisasi kueri *time-series* untuk pencatatan riwayat harga komoditas dalam jangka panjang. Skema ini mencakup 10 tabel inti dengan indeks teroptimasi dan kebijakan partisi data.

---

## 1. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    ROLES ||--o{ USERS : "memiliki"
    USERS ||--o{ API_KEYS : "mengeluarkan"
    USERS ||--o{ WATCH_ITEMS : "membuat"
    USERS ||--o{ AUDIT_LOGS : "memicu"
    
    MARKETPLACES ||--o{ WATCH_ITEMS : "menjadi target"
    MARKETPLACES ||--o{ SCRAPE_RESULTS : "menyediakan"
    
    WATCH_ITEMS ||--o{ SCRAPE_JOBS : "dieksekusi dalam"
    WATCH_ITEMS ||--o{ SCRAPE_RESULTS : "menghasilkan"
    WATCH_ITEMS ||--o{ PRICE_HISTORY : "memiliki riwayat"
    
    SCRAPE_JOBS ||--o{ SCRAPE_RESULTS : "memuat hasil"
    SCRAPE_JOBS ||--o{ RAW_SNAPSHOTS : "menyimpan dump"
    
    SCRAPE_RESULTS ||--|| PRICE_HISTORY : "mencatat time-series"

    USERS {
        uuid id PK
        string email UK
        string name
        string password_hash
        uuid role_id FK
        boolean is_active
        timestamp created_at
    }

    WATCH_ITEMS {
        uuid id PK
        uuid user_id FK
        uuid marketplace_id FK
        string label
        string keyword_or_url
        string input_type
        string frequency
        jsonb config_fields
        boolean is_active
        timestamp created_at
    }

    SCRAPE_JOBS {
        uuid id PK
        uuid watch_item_id FK
        string status
        timestamp started_at
        timestamp finished_at
        integer duration_ms
        text error_message
        integer retry_count
    }

    SCRAPE_RESULTS {
        uuid id PK
        uuid job_id FK
        uuid watch_item_id FK
        uuid marketplace_id FK
        string product_name
        string brand
        numeric price_current
        numeric price_original
        numeric discount_pct
        integer units_sold
        numeric rating
        integer review_count
        string store_name
        string store_location
        string stock_status
        text product_url
        timestamp scraped_at
    }

    PRICE_HISTORY {
        bigserial id PK
        uuid watch_item_id FK
        uuid scrape_result_id FK
        numeric price
        timestamp recorded_at
    }
```

---

## 2. Definisi Skema Tabel Lengkap (DDL PostgreSQL)

### 2.1 Tabel `roles`
Menyimpan peran pengguna sistem.
```sql
CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(50) NOT NULL UNIQUE, -- 'ADMIN', 'CLIENT_USER', 'VIEWER'
    description TEXT,
    permissions JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO roles (name, description, permissions) VALUES 
('ADMIN', 'Super administrator sistem dengan akses penuh', '{"all": true}'::jsonb),
('CLIENT_USER', 'Akun tim operasional/klien Jalanin Web', '{"watch_items": ["create", "read", "update", "delete"], "export": true, "api_access": true}'::jsonb),
('VIEWER', 'Akses read-only dashboard', '{"watch_items": ["read"], "export": true, "api_access": false}'::jsonb);
```

### 2.2 Tabel `users`
Akun pengguna yang memiliki akses ke dashboard dan API.
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    email VARCHAR(255) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    organization_name VARCHAR(150) DEFAULT 'Jalanin Web',
    max_watch_items INT NOT NULL DEFAULT 20, -- Kuota produk pantauan
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

### 2.3 Tabel `api_keys`
Token autentikasi untuk akses integrasi ERP atau sistem pihak ketiga.
```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL, -- Contoh: 'ERP Jalanin Web Production'
    key_hash VARCHAR(64) NOT NULL UNIQUE, -- SHA-256 Hash dari token asli
    prefix VARCHAR(10) NOT NULL, -- Contoh: 'aps_live_' untuk identifikasi visual
    last_used_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_api_keys_lookup ON api_keys(key_hash) WHERE is_active = TRUE;
```

### 2.4 Tabel `marketplaces`
Katalog platform target scraping beserta status adapter masing-masing.
```sql
CREATE TABLE marketplaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL UNIQUE, -- 'Tokopedia', 'Shopee', 'PIHPS Nasional'
    slug VARCHAR(50) NOT NULL UNIQUE,  -- 'tokopedia', 'shopee', 'pihps'
    base_url VARCHAR(255) NOT NULL,
    adapter_status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE', -- 'ACTIVE', 'DEGRADED', 'DISABLED'
    rate_limit_delay_ms INT NOT NULL DEFAULT 4000,
    config JSONB DEFAULT '{}'::jsonb,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO marketplaces (name, slug, base_url, adapter_status, rate_limit_delay_ms) VALUES
('Tokopedia', 'tokopedia', 'https://www.tokopedia.com', 'ACTIVE', 5000),
('Shopee Indonesia', 'shopee', 'https://shopee.co.id', 'ACTIVE', 6000),
('PIHPS Nasional (Pangan)', 'pihps', 'https://www.bi.go.id/hargapangan', 'ACTIVE', 3000);
```

### 2.5 Tabel `watch_items`
Daftar produk acuan yang dipantau oleh setiap pengguna.
```sql
CREATE TABLE watch_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    marketplace_id UUID NOT NULL REFERENCES marketplaces(id) ON DELETE RESTRICT,
    label VARCHAR(200) NOT NULL, -- Contoh: 'Minyak Goreng Bimoli 2 Liter'
    input_type VARCHAR(20) NOT NULL DEFAULT 'URL', -- 'URL' atau 'KEYWORD'
    keyword_or_url TEXT NOT NULL,
    frequency VARCHAR(30) NOT NULL DEFAULT 'DAILY', -- 'HOURLY', 'DAILY', 'MANUAL'
    schedule_time TIME DEFAULT '06:00:00',
    unit_category VARCHAR(20) NOT NULL DEFAULT 'LITER' CHECK (unit_category IN ('KG', 'LITER', 'PCS', 'GRAM')),
    unit_quantity NUMERIC(10,2) DEFAULT 2.00,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_watch_items_user ON watch_items(user_id);
CREATE INDEX idx_watch_items_active ON watch_items(marketplace_id, is_active);
```

### 2.6 Tabel `scrape_jobs`
Catatan setiap pemanggilan proses eksekusi scraping (audit antrean).
```sql
CREATE TABLE scrape_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    watch_item_id UUID NOT NULL REFERENCES watch_items(id) ON DELETE CASCADE,
    idempotency_key VARCHAR(120) UNIQUE NOT NULL, -- Format: '{watch_item_id}_{trigger_type}_{YYYY-MM-DD}'
    trigger_type VARCHAR(20) NOT NULL DEFAULT 'SCHEDULED', -- 'SCHEDULED', 'MANUAL_WEB', 'MANUAL_API'
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING', -- 'PENDING', 'RUNNING', 'SUCCESS', 'FAILED', 'RETRY'
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    duration_ms INT,
    error_message TEXT,
    retry_count INT NOT NULL DEFAULT 0,
    worker_node VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scrape_jobs_item ON scrape_jobs(watch_item_id, created_at DESC);
CREATE INDEX idx_scrape_jobs_status ON scrape_jobs(status);
```

### 2.7 Tabel `scrape_results`
Data produk terstruktur hasil parsing tervalidasi dari job scraping.
```sql
CREATE TABLE scrape_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES scrape_jobs(id) ON DELETE CASCADE,
    watch_item_id UUID NOT NULL REFERENCES watch_items(id) ON DELETE CASCADE,
    marketplace_id UUID NOT NULL REFERENCES marketplaces(id) ON DELETE RESTRICT,
    
    -- Pilar 1: Identitas Produk
    platform_product_id VARCHAR(100),       -- ID unik produk di Tokopedia/Shopee
    platform_shop_id VARCHAR(100),          -- ID unik toko di marketplace
    product_name TEXT NOT NULL,
    brand VARCHAR(150),
    category_breadcrumb JSONB DEFAULT '[]'::jsonb, -- ['Makanan', 'Minyak', 'Minyak Goreng']
    specifications JSONB DEFAULT '{}'::jsonb,      -- berat, kemasan, kedaluwarsa, dll.
    description_text TEXT,
    image_urls JSONB DEFAULT '[]'::jsonb,          -- Galeri URL foto produk
    
    -- Pilar 2: Harga, Promo & Grosir
    price_current NUMERIC(15,2) NOT NULL,          -- Harga bersih saat ini (IDR)
    price_original NUMERIC(15,2),                  -- Harga sebelum diskon (IDR)
    discount_pct NUMERIC(5,2) DEFAULT 0.00,
    price_min_variant NUMERIC(15,2),               -- Rentang varian termurah
    price_max_variant NUMERIC(15,2),               -- Rentang varian termahal
    variants_data JSONB DEFAULT '[]'::jsonb,       -- List seluruh varian & harga masing-masing
    wholesale_tiers JSONB DEFAULT '[]'::jsonb,     -- [{min_qty: 10, unit_price: 33500}]
    promo_labels JSONB DEFAULT '[]'::jsonb,        -- ['Cashback 5%', 'Gratis Ongkir']
    is_flash_sale BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- Pilar 3: Penjualan & Sentimen Ulasan
    units_sold INT DEFAULT 0,
    rating NUMERIC(3,2) DEFAULT 0.00,
    review_count INT DEFAULT 0,
    rating_distribution JSONB DEFAULT '{"star_5": 0, "star_4": 0, "star_3": 0, "star_2": 0, "star_1": 0}'::jsonb,
    top_negative_reviews JSONB DEFAULT '[]'::jsonb, -- Cuplikan ulasan komplain bintang 1-2
    wishlist_count INT DEFAULT 0,
    
    -- Pilar 4: Stok & Aturan Pembelian
    stock_status VARCHAR(50) DEFAULT 'IN_STOCK',    -- 'IN_STOCK', 'OUT_OF_STOCK', 'LIMITED'
    stock_quantity INT,
    min_order_qty INT DEFAULT 1,
    max_order_qty INT,
    
    -- Pilar 5: Profil Toko
    store_name VARCHAR(200),
    store_url TEXT,
    store_city VARCHAR(150),
    store_type VARCHAR(50),                         -- 'Official Store', 'Power Merchant', 'Star'
    store_rating NUMERIC(3,2),
    store_joined_date VARCHAR(50),
    response_rate NUMERIC(5,2),                     -- Persentase balas chat
    
    -- Pilar 6: Logistik & Pengiriman
    origin_city VARCHAR(150),
    supported_couriers JSONB DEFAULT '[]'::jsonb,   -- ['JNE Trucking', 'Sentral Cargo', 'GoSend']
    free_shipping_tag BOOLEAN NOT NULL DEFAULT FALSE,
    package_weight_gram INT,
    
    -- Pilar 7: Posisi Pencarian (Khusus Mode Keyword)
    search_rank_position INT,                      -- Ranking nomor 1-60 di halaman search
    search_page_number INT DEFAULT 1,
    is_promoted_ad BOOLEAN NOT NULL DEFAULT FALSE, -- Label iklan / sponsor (TopAds)
    total_search_results INT,                      -- Total persaingan keyword
    
    -- Metadata Teknis & Keterlacakan
    product_url TEXT NOT NULL,
    is_anomalous BOOLEAN NOT NULL DEFAULT FALSE,
    anomaly_reason TEXT,
    scraped_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scrape_results_lookup ON scrape_results(watch_item_id, scraped_at DESC);
CREATE INDEX idx_scrape_results_price ON scrape_results(watch_item_id, price_current);
CREATE INDEX idx_scrape_results_search_rank ON scrape_results(watch_item_id, search_rank_position) WHERE search_rank_position IS NOT NULL;
CREATE INDEX idx_scrape_results_gin_wholesale ON scrape_results USING GIN (wholesale_tiers);
CREATE INDEX idx_scrape_results_gin_variants ON scrape_results USING GIN (variants_data);
```

### 2.8 Tabel `price_history` (Time-Series Table)
Rekapitulasi linimasa harga murni untuk komputasi analitik dan grafik tren.
```sql
CREATE TABLE price_history (
    id BIGSERIAL PRIMARY KEY,
    watch_item_id UUID NOT NULL REFERENCES watch_items(id) ON DELETE CASCADE,
    scrape_result_id UUID NOT NULL REFERENCES scrape_results(id) ON DELETE CASCADE,
    price NUMERIC(15,2) NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_price_history_ts ON price_history(watch_item_id, recorded_at ASC);
```

### 2.9 Tabel `raw_snapshots`
Referensi jejak audit snapshot file mentah (HTML/JSON) yang tersimpan di disk.
```sql
CREATE TABLE raw_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES scrape_jobs(id) ON DELETE CASCADE,
    source_url TEXT NOT NULL,
    content_type VARCHAR(50) NOT NULL DEFAULT 'text/html',
    file_path TEXT NOT NULL,             -- Contoh: '/var/snapshots/aps/2026-11-20/job_xyz.html.gz'
    file_size_bytes INT,
    file_purged BOOLEAN NOT NULL DEFAULT FALSE,
    purged_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_raw_snapshots_retention ON raw_snapshots(created_at) WHERE file_purged = FALSE;

CREATE INDEX idx_raw_snapshots_job ON raw_snapshots(job_id);
```

### 2.10 Tabel `audit_logs`
Catatan seluruh tindakan administratif dan pengubahan sistem.
```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,        -- 'CREATE_WATCH_ITEM', 'REVOKE_API_KEY'
    entity_type VARCHAR(50) NOT NULL,    -- 'watch_item', 'api_key', 'system'
    entity_id VARCHAR(100),
    old_value JSONB,
    new_value JSONB,
    ip_address VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_logs_user ON audit_logs(user_id, created_at DESC);
```

---

## 3. Strategi Partisi & Retensi Data

1. **Tabel `price_history` & `scrape_results`:**
   - Pertumbuhan data diestimasi 100 SKU x 365 hari = 36.500 baris/tahun (masih sangat ringan untuk PostgreSQL).
   - Pada Fase Enterprise (>1.000 SKU), tabel `price_history` di-partisi per kuartal (`PARTITION BY RANGE (recorded_at)`).
2. **Kebijakan Retensi File Mentah (`raw_snapshots`):**
   - File `.html.gz` di disk server dipertahankan selama **30 hari**.
   - Skrip cron mingguan menghapus snapshot fisik berumur >30 hari untuk menghemat ruang disk, namun metadata di database tetap ada dengan flag `file_purged = TRUE`.
3. **Data Harga Historis:**
   - Data angka harga di `price_history` bersifat **permanen (tidak pernah dihapus)** guna menyediakan analisis komparasi harga YoY (Year-over-Year).

---

## 4. Pertanyaan Terbuka Dokumen 02
- [x] **Primary Key Standard:** Menggunakan `UUIDv4` untuk seluruh tabel entitas bisnis demi keamanan ID dan kemudahan integrasi API, serta `BIGSERIAL` untuk tabel riwayat time-series densitas tinggi.
- [ ] Apakah Jalanin Web membutuhkan pencatatan ongkos kirim (ongkir) per wilayah ke database harga? *(Standar PoC: Harga murni produk; ongkir dicatat di Fase 2)*.
