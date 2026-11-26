"""Data models for APS - 7 Pillars Extraction Schema."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Dict, Any, List


@dataclass
class ScrapedProduct:
    """Model standar hasil scraping yang mencakup seluruh 7 pilar intelijen pasar."""
    # Wajib Inti
    product_name: str
    price_current: Decimal
    product_url: str
    marketplace_slug: str

    # Pilar 1: Identitas Produk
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

    # Pilar 3: Penjualan & Sentimen Ulasan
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

    # Pilar 5: Profil Toko
    store_name: Optional[str] = None
    store_url: Optional[str] = None
    store_city: Optional[str] = None
    store_type: Optional[str] = None
    store_rating: Optional[Decimal] = None
    store_joined_date: Optional[str] = None
    response_rate: Optional[Decimal] = None

    # Pilar 6: Logistik & Pengiriman
    origin_city: Optional[str] = None
    supported_couriers: List[str] = field(default_factory=list)
    free_shipping_tag: bool = False
    package_weight_gram: Optional[int] = None

    # Pilar 7: Posisi Pencarian (Khusus Mode Keyword)
    search_rank_position: Optional[int] = None
    search_page_number: int = 1
    is_promoted_ad: bool = False
    total_search_results: Optional[int] = None

    # Metadata Teknis
    raw_payload: Optional[Dict[str, Any]] = None
    scraped_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_anomalous: bool = False
    anomaly_reason: Optional[str] = None
