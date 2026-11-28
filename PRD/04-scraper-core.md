# PRD 04: Spesifikasi Scraper Core Engine & Data Pipeline

**Kode Dokumen:** APS-PRD-04  
**Versi:** 1.0.0  
**Tanggal:** 20 November 2026  
**Status:** Disetujui  
**Penulis:** Principal Web Scraping Engineer & Architect

---

## Ringkasan Eksekutif
Dokumen ini mendefinisikan arsitektur mesin inti **Scraper Core**. Modul ini bertanggung jawab atas siklus hidup ekstraksi data dari marketplace target, mencakup pemilihan antarmuka *Adapter*, pemisahan *Fetcher* vs *Parser*, validasi keaslian harga, penanganan varian produk palsu, normalisasi satuan komoditas pangan, hingga pencatatan ke database secara aman dan terisolasi.

---

## 1. Antarmuka Standar Adapter (BaseMarketplaceAdapter)

Setiap adapter marketplace (Tokopedia, Shopee, dsb.) **WAJIB** merupakan turunan dari kelas abstrak Python berikut:

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Dict, Any

@dataclass
class ScrapedProduct:
    """Skema data komprehensif 7 pilar untuk semua platform e-commerce."""
    # Wajib Inti
    product_name: str
    price_current: Decimal
    product_url: str
    marketplace_slug: str
    
    # Pilar 1: Identitas
    platform_product_id: Optional[str] = None
    platform_shop_id: Optional[str] = None
    brand: Optional[str] = None
    category_breadcrumb: List[str] = field(default_factory=list)
    specifications: Dict[str, Any] = field(default_factory=dict)
    description_text: Optional[str] = None
    image_urls: List[str] = field(default_factory=list)
    
    # Pilar 2: Harga, Promo & Grosir
    price_original: Optional[Decimal] = None
    discount_pct: Decimal = Decimal("0.00")
    price_min_variant: Optional[Decimal] = None
    price_max_variant: Optional[Decimal] = None
    variants_data: List[Dict[str, Any]] = field(default_factory=list)
    wholesale_tiers: List[Dict[str, Any]] = field(default_factory=list)
    promo_labels: List[str] = field(default_factory=list)
    is_flash_sale: bool = False
    
    # Pilar 3: Penjualan & Sentimen
    units_sold: int = 0
    rating: Decimal = Decimal("0.00")
    review_count: int = 0
    rating_distribution: Dict[str, int] = field(default_factory=dict)
    top_negative_reviews: List[Dict[str, Any]] = field(default_factory=list)
    wishlist_count: int = 0
    
    # Pilar 4: Stok & Aturan Beli
    stock_status: str = "IN_STOCK"
    stock_quantity: Optional[int] = None
    min_order_qty: int = 1
    max_order_qty: Optional[int] = None
    
    # Pilar 5: Toko
    store_name: Optional[str] = None
    store_url: Optional[str] = None
    store_city: Optional[str] = None
    store_type: Optional[str] = None
    store_rating: Optional[Decimal] = None
    store_joined_date: Optional[str] = None
    response_rate: Optional[Decimal] = None
    
    # Pilar 6: Logistik
    origin_city: Optional[str] = None
    supported_couriers: List[str] = field(default_factory=list)
    free_shipping_tag: bool = False
    package_weight_gram: Optional[int] = None
    
    # Pilar 7: Posisi Pencarian
    search_rank_position: Optional[int] = None
    search_page_number: int = 1
    is_promoted_ad: bool = False
    total_search_results: Optional[int] = None
    
    # Keterlacakan Sistem
    raw_payload: Optional[Dict[str, Any]] = None
    scraped_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_anomalous: bool = False
    anomaly_reason: Optional[str] = None

class BaseMarketplaceAdapter(ABC):
    # Antarmuka wajib yang diimplementasikan oleh setiap adapter e-commerce
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.marketplace_slug = config.get("slug", "unknown")
        
    @abstractmethod
    async def fetch(self, target_url_or_keyword: str) -> str:
        # Mengambil data mentah (HTML atau JSON string) dari target publik
        pass

    @abstractmethod
    def parse(self, raw_content: str, source_url: str) -> ScrapedProduct:
        # Mengekstraksi field terstruktur dari HTML/JSON mentah
        pass

    @abstractmethod
    def validate_url(self, url: str) -> bool:
        # Memvalidasi apakah URL sesuai dengan format domain yang didukung
        pass
```

---

## 2. Pipeline Ekstraksi 5 Tahap (The 5-Stage Scraping Pipeline)

```mermaid
flowchart LR
    A["1. Fetch\n(Playwright/HTTPX)"] --> B["2. Parse\n(BeautifulSoup/Scrapling)"]
    B --> C["3. Validate\n(Price > 0, Not Variant)"]
    C --> D["4. Normalize\n(Satuan L/Kg, Strip IDR)"]
    D --> E["5. Persist\n(DB & Snapshot Disk)"]
```

### Tahap 1: Fetch (Pengambilan Konten Mentah)
- **Engine:** Playwright Chromium Headless dengan konfigurasi stealth context atau HTTPX Async client untuk endpoint publik ringan.
- **Snapshot:** Konten mentah disimpan seketika ke disk server lokal (`/var/snapshots/aps/YYYY-MM-DD/job_{id}.html.gz`) sebelum proses parsing dimulai.

### Tahap 2: Parse (Ekstraksi Field)
- Memetakan selector CSS / JSON state halaman ke model `ScrapedProduct`.
- Jika selector utama gagal menemukan elemen, adapter mencoba fallback selector otomatis.

### Tahap 3: Validate (Quality Gate & Deteksi Anomali)
Engine menerapkan aturan validasi ketat sebelum data disetujui:
1. **Aturan Harga Wajib Positif:** Harga bersih `price_current` harus berupa angka desimal > 0. Jika Rp 0 atau None, job ditandai `FAILED_INVALID_PRICE`.
2. **Filter Trik Varian Palsu:** Seringkali penjual di marketplace membuat listing "Minyak Goreng 2L" dengan harga Rp2.000, padahal harga itu untuk varian "Corong Plastik / Bubble Wrap". Sistem mendeteksi nama varian terpilih; jika nama varian tidak mengandung kata kunci komoditas yang dicari, produk ditolak.
3. **Deteksi Lonjakan Harga (Tiered Price Anomaly Detection):**
   - Sistem membandingkan harga yang diekstrak dengan rata-rata bergerak 7 hari sebelumnya (*7-day moving average*) untuk Watch Item tersebut.
   - **Tier 1 (Warning Alert > 25%):** Jika deviasi harga naik/turun > 25%, sistem mengirim notifikasi peringatan harian ke tim procurement Jalanin Web.
   - **Tier 2 (Critical Anomaly Flag > 50%):** Jika deviasi harga > 50%, flag `is_anomalous = TRUE` disematkan di database dan alert kritis dikirim ke tim engineering untuk verifikasi indikasi kesalahan varian / penipuan toko.

### Tahap 4: Normalize (Standarisasi Satuan)
- Membersihkan format string harga: `"Rp 34.500"` diubah menjadi `Decimal("34500.00")`.
- Normalisasi teks volume/berat:
  - `"2000 ml"`, `"2 Liter"`, `"2L"`, `"2 ltr"` dinormalisasi menjadi basis `2.00` dengan unit `LITER`.
  - `"1 kg"`, `"1.000 gram"`, `"1000 gr"` dinormalisasi menjadi basis `1.00` dengan unit `KG`.

### Tahap 5: Persist (Penyimpanan Transaksional)
- Menulis record ke `scrape_results`.
- Menulis baris append-only ke `price_history`.
- Memperbarui status job di `scrape_jobs` menjadi `SUCCESS`.

---

## 3. Deteksi Perubahan Tampilan & Self-Healing

Jika marketplace mengubah struktur class CSS mereka:
1. Adapter mendeteksi bahwa selector kritis (harga atau nama produk) mengembalikan nilai kosong padahal status HTTP adalah 200 OK.
2. Sistem mencatat log `ALERT_SELECTOR_CHANGED` dengan menyertakan tautan snapshot HTML mentah yang tersimpan.
3. Marketplace terkait otomatis diubah statusnya menjadi `DEGRADED` di dashboard, memberi sinyal visual kepada admin untuk memperbarui rule parsing.

---

## 4. Kebutuhan Fungsional Scraper Core

- **FR-SCR-001:** Scraper wajib berjalan secara independen dan dapat dieksekusi via CLI command: `python -m aps.scraper.cli run --watch-item-id=<UUID>`.
- **FR-SCR-002:** Scraper wajib memberlakukan batas waktu (timeout) 45 detik per pengambilan URL.
- **FR-SCR-003:** Engine wajib mendukung injeksi User-Agent realistis yang dirotasi secara berkala.
- **FR-SCR-004:** Scraper dilarang keras menyimpan kredensial atau cookie sesi ber-login ke dalam kode.

---

## 5. Skenario Pengujian (Unit Test Fixtures)
- **TC-SCR-01:** Ekstraksi halaman Tokopedia normal menghasilkan harga numerik bersih dalam IDR.
- **TC-SCR-02:** Halaman produk diskon menghasilkan `price_current` (harga bayar) dan `price_original` (harga coret) secara akurat.
- **TC-SCR-03:** Harga anomali (misal Rp 100 untuk beras 5kg) berhasil diberi tanda `is_anomalous = TRUE`.
- **TC-SCR-04:** Halaman produk stok habis (*out of stock*) terdeteksi dengan status `stock_status = 'OUT_OF_STOCK'`.

---

## 6. Pertanyaan Terbuka Dokumen 04
- [ ] Apakah diperlukan penyimpanan gambar thumbnail produk ke storage lokal? *(Rekomendasi PoC: Simpan URL gambar publiknya saja di database untuk menghemat ruang disk VPS)*.
