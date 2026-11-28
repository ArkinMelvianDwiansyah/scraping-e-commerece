"""SQLAlchemy ORM models mirroring PRD 02 and 001_initial_schema.sql."""
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, List, Dict, Any

from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def gen_uuid() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Role(Base):
    __tablename__ = "roles"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(50), unique=True, nullable=False)  # 'ADMIN', 'CLIENT_USER', 'VIEWER'
    description = Column(Text, nullable=True)
    permissions = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    users = relationship("User", back_populates="role")


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    role_id = Column(String(36), ForeignKey("roles.id"), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False)
    password_hash = Column(String(255), nullable=False)
    organization_name = Column(String(150), default="Jalanin Web")
    max_watch_items = Column(Integer, default=20)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    role = relationship("Role", back_populates="users")
    api_keys = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    watch_items = relationship("WatchItem", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    key_hash = Column(String(64), unique=True, nullable=False, index=True)
    prefix = Column(String(10), nullable=False, default="aps_live_")
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="api_keys")


class Marketplace(Base):
    __tablename__ = "marketplaces"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(100), unique=True, nullable=False)
    slug = Column(String(50), unique=True, nullable=False)  # 'tokopedia', 'shopee', 'pihps'
    base_url = Column(String(255), nullable=False)
    adapter_status = Column(String(30), default="ACTIVE")  # 'ACTIVE', 'DEGRADED', 'DISABLED'
    rate_limit_delay_ms = Column(Integer, default=4000)
    config = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    watch_items = relationship("WatchItem", back_populates="marketplace")
    scrape_results = relationship("ScrapeResult", back_populates="marketplace")


class WatchItem(Base):
    __tablename__ = "watch_items"
    __table_args__ = (
        UniqueConstraint("user_id", "keyword_or_url", name="uq_user_watch_item"),
    )

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    marketplace_id = Column(String(36), ForeignKey("marketplaces.id"), nullable=False)
    label = Column(String(200), nullable=False)
    input_type = Column(String(20), default="URL")  # 'URL' or 'KEYWORD'
    keyword_or_url = Column(String(500), nullable=False)
    frequency = Column(String(30), default="DAILY")  # 'HOURLY', 'DAILY', 'MANUAL'
    schedule_time = Column(String(10), default="06:00:00")
    unit_category = Column(String(20), default="LITER")  # 'KG', 'LITER', 'PCS', 'GRAM'
    unit_quantity = Column(Numeric(10, 2), default=Decimal("1.00"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="watch_items")
    marketplace = relationship("Marketplace", back_populates="watch_items")
    jobs = relationship("ScrapeJob", back_populates="watch_item", cascade="all, delete-orphan")
    results = relationship("ScrapeResult", back_populates="watch_item", cascade="all, delete-orphan")
    price_histories = relationship("PriceHistory", back_populates="watch_item", cascade="all, delete-orphan")


class ScrapeJob(Base):
    __tablename__ = "scrape_jobs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    watch_item_id = Column(String(36), ForeignKey("watch_items.id", ondelete="CASCADE"), nullable=False, index=True)
    idempotency_key = Column(String(120), unique=True, nullable=False)
    trigger_type = Column(String(20), default="SCHEDULED")  # 'SCHEDULED', 'MANUAL_WEB', 'MANUAL_API'
    status = Column(String(30), default="PENDING", index=True)  # 'PENDING', 'RUNNING', 'SUCCESS', 'FAILED', 'RETRY'
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    worker_node = Column(String(100), default="worker-core")
    created_at = Column(DateTime(timezone=True), default=utc_now)

    watch_item = relationship("WatchItem", back_populates="jobs")
    results = relationship("ScrapeResult", back_populates="job", cascade="all, delete-orphan")


class ScrapeResult(Base):
    __tablename__ = "scrape_results"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    job_id = Column(String(36), ForeignKey("scrape_jobs.id", ondelete="CASCADE"), nullable=False)
    watch_item_id = Column(String(36), ForeignKey("watch_items.id", ondelete="CASCADE"), nullable=False, index=True)
    marketplace_id = Column(String(36), ForeignKey("marketplaces.id"), nullable=False)

    # Pilar 1: Identitas Produk
    platform_product_id = Column(String(100), nullable=True)
    platform_shop_id = Column(String(100), nullable=True)
    product_name = Column(Text, nullable=False)
    brand = Column(String(150), nullable=True)
    category_breadcrumb = Column(JSON, default=list)
    specifications = Column(JSON, default=dict)
    description_text = Column(Text, nullable=True)
    image_urls = Column(JSON, default=list)

    # Pilar 2: Harga, Promo & Grosir
    price_current = Column(Numeric(15, 2), nullable=False)
    price_original = Column(Numeric(15, 2), nullable=True)
    discount_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    price_min_variant = Column(Numeric(15, 2), nullable=True)
    price_max_variant = Column(Numeric(15, 2), nullable=True)
    variants_data = Column(JSON, default=list)
    wholesale_tiers = Column(JSON, default=list)
    promo_labels = Column(JSON, default=list)
    is_flash_sale = Column(Boolean, default=False)

    # Pilar 3: Penjualan & Sentimen Pasar
    units_sold = Column(Integer, default=0)
    rating = Column(Numeric(3, 2), default=Decimal("0.00"))
    review_count = Column(Integer, default=0)
    rating_distribution = Column(JSON, default=dict)
    top_negative_reviews = Column(JSON, default=list)
    wishlist_count = Column(Integer, default=0)

    # Pilar 4: Stok & Aturan Beli
    stock_status = Column(String(30), default="IN_STOCK")
    stock_quantity = Column(Integer, nullable=True)
    min_order_qty = Column(Integer, default=1)
    max_order_qty = Column(Integer, nullable=True)

    # Pilar 5: Profil Toko
    store_name = Column(String(200), nullable=True)
    store_url = Column(Text, nullable=True)
    store_city = Column(String(100), nullable=True)
    store_type = Column(String(50), nullable=True)
    store_rating = Column(Numeric(3, 2), nullable=True)
    store_joined_date = Column(String(50), nullable=True)
    response_rate = Column(Numeric(5, 2), nullable=True)

    # Pilar 6: Logistik & Pengiriman
    origin_city = Column(String(100), nullable=True)
    supported_couriers = Column(JSON, default=list)
    free_shipping_tag = Column(Boolean, default=False)
    package_weight_gram = Column(Integer, nullable=True)

    # Pilar 7: Posisi Pencarian
    search_rank_position = Column(Integer, nullable=True)
    search_page_number = Column(Integer, default=1)
    is_promoted_ad = Column(Boolean, default=False)
    total_search_results = Column(Integer, nullable=True)

    # Audit & Validasi
    product_url = Column(Text, nullable=False)
    raw_snapshot_path = Column(Text, nullable=True)
    is_anomalous = Column(Boolean, default=False)
    anomaly_reason = Column(Text, nullable=True)
    scraped_at = Column(DateTime(timezone=True), default=utc_now)

    job = relationship("ScrapeJob", back_populates="results")
    watch_item = relationship("WatchItem", back_populates="results")
    marketplace = relationship("Marketplace", back_populates="scrape_results")


class PriceHistory(Base):
    """Tabel murni Append-Only untuk mencatat pergerakan harga tanpa kueri UPDATE."""
    __tablename__ = "price_history"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    watch_item_id = Column(String(36), ForeignKey("watch_items.id", ondelete="CASCADE"), nullable=False, index=True)
    scrape_result_id = Column(String(36), ForeignKey("scrape_results.id", ondelete="CASCADE"), nullable=False)
    price = Column(Numeric(15, 2), nullable=False)
    original_price = Column(Numeric(15, 2), nullable=True)
    discount_pct = Column(Numeric(5, 2), default=Decimal("0.00"))
    unit_category = Column(String(20), default="PCS")
    unit_quantity = Column(Numeric(10, 2), default=Decimal("1.00"))
    price_per_unit = Column(Numeric(15, 2), nullable=False)
    is_anomalous = Column(Boolean, default=False)
    recorded_at = Column(DateTime(timezone=True), default=utc_now, index=True)

    watch_item = relationship("WatchItem", back_populates="price_histories")


class OwnProduct(Base):
    """Produk internal Jalanin Web / Sales SKU untuk perbandingan posisi harga pasar."""
    __tablename__ = "own_products"
    __table_args__ = (
        UniqueConstraint("user_id", "sku", name="uq_user_own_sku"),
    )

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sku = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    brand = Column(String(100), default="Jalanin Web")
    category = Column(String(100), default="Pangan")
    unit_category = Column(String(20), default="KG")  # KG, LITER, PCS
    unit_quantity = Column(Numeric(10, 2), default=Decimal("1.00"))
    cost_price = Column(Numeric(15, 2), nullable=True)  # Harga Pokok / Modal
    target_price = Column(Numeric(15, 2), nullable=False)  # Harga Jual Kita
    min_margin_pct = Column(Numeric(5, 2), default=Decimal("10.00"))  # Margin minimum
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    mappings = relationship("ProductMapping", back_populates="own_product", cascade="all, delete-orphan")


class ProductMapping(Base):
    """Hubungan antara SKU produk kita dengan produk kompetitor di marketplace."""
    __tablename__ = "product_mappings"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    own_product_id = Column(String(36), ForeignKey("own_products.id", ondelete="CASCADE"), nullable=False, index=True)
    marketplace_slug = Column(String(50), default="tokopedia")
    marketplace_url = Column(Text, nullable=False)
    competitor_product_name = Column(String(255), nullable=False)
    competitor_store_name = Column(String(150), nullable=True)
    match_confidence = Column(Numeric(3, 2), default=Decimal("1.00"))
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    own_product = relationship("OwnProduct", back_populates="mappings")


class ResearchRun(Base):
    """Pencarian keyword dan riset pasar massal yang tersimpan."""
    __tablename__ = "research_runs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False)
    keyword = Column(String(200), nullable=False)
    platforms = Column(JSON, default=list)
    target_size = Column(JSON, nullable=True)
    filters = Column(JSON, default=dict)
    item_count = Column(Integer, default=0)
    min_price = Column(Numeric(15, 2), nullable=True)
    avg_price = Column(Numeric(15, 2), nullable=True)
    max_price = Column(Numeric(15, 2), nullable=True)
    median_price = Column(Numeric(15, 2), nullable=True)
    status = Column(String(30), default="COMPLETED")  # PENDING, RUNNING, COMPLETED, FAILED
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)

    items = relationship("ResearchRunItem", back_populates="research_run", cascade="all, delete-orphan")


class ResearchRunItem(Base):
    """Item produk hasil riset pasar tersimpan."""
    __tablename__ = "research_run_items"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    run_id = Column(String(36), ForeignKey("research_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    platform = Column(String(50), default="tokopedia")
    platform_product_id = Column(String(100), nullable=True)
    product_name = Column(Text, nullable=False)
    price = Column(Numeric(15, 2), nullable=False)
    unit_price = Column(Numeric(15, 2), nullable=False)
    unit_category = Column(String(20), default="PCS")
    unit_quantity = Column(Numeric(10, 2), default=Decimal("1.00"))
    size_label = Column(String(100), nullable=True)
    is_sachet = Column(Boolean, default=False)
    is_bundle = Column(Boolean, default=False)
    store_name = Column(String(150), nullable=True)
    store_city = Column(String(100), nullable=True)
    rating = Column(Numeric(3, 2), default=Decimal("0.00"))
    units_sold = Column(Integer, default=0)
    product_url = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    research_run = relationship("ResearchRun", back_populates="items")


# =============================================================================
# TAHAP 2 MODELS: COMPETITORS, ALERTS, & DAILY SCHEDULER
# =============================================================================

class TrackedCompetitor(Base):
    """Toko kompetitor yang ditandai (starred/pinned) oleh sales."""
    __tablename__ = "tracked_competitors"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    store_name = Column(String(150), nullable=False, index=True)
    store_city = Column(String(100), nullable=True)
    marketplace_slug = Column(String(50), default="tokopedia")
    store_url = Column(Text, nullable=True)
    store_tier = Column(String(50), default="Power Merchant")  # Official Store, Power Merchant, Reguler
    is_starred = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AlertRule(Base):
    """Aturan ambang batas alert harga & kompetitor."""
    __tablename__ = "alert_rules"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_type = Column(String(50), nullable=False)  # UNDERCUT_MARGIN, PRICE_DROP, STOCK_OUT, NEW_SELLER
    target_own_product_id = Column(String(36), ForeignKey("own_products.id", ondelete="SET NULL"), nullable=True)
    threshold_pct = Column(Numeric(5, 2), default=Decimal("5.00"))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class AlertEvent(Base):
    """Kejadian peringatan harga (alert feed)."""
    __tablename__ = "alert_events"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_type = Column(String(50), nullable=False)  # UNDERCUT_MARGIN, PRICE_DROP, STOCK_OUT, NEW_SELLER
    severity = Column(String(20), default="WARNING")  # CRITICAL, WARNING, INFO
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    product_name = Column(String(255), nullable=True)
    store_name = Column(String(150), nullable=True)
    old_price = Column(Numeric(15, 2), nullable=True)
    new_price = Column(Numeric(15, 2), nullable=True)
    is_acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, index=True)


class DailyScheduleConfig(Base):
    """Konfigurasi jadwal auto-scrape pagi (06:00 WIB)."""
    __tablename__ = "daily_schedule_configs"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    cron_time = Column(String(10), default="06:00")
    is_active = Column(Boolean, default=True)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    last_status = Column(String(30), default="IDLE")  # IDLE, RUNNING, SUCCESS, FAILED
    last_items_scraped = Column(Integer, default=0)
    last_duration_sec = Column(Numeric(6, 2), default=Decimal("0.00"))
    log_summary = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)


class UserSession(Base):
    """Sesi login pengguna web (Admin & Sales) dengan token ter-hash."""
    __tablename__ = "user_sessions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    role_name = Column(String(50), nullable=False)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    user = relationship("User", back_populates="sessions")
