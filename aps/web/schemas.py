"""Pydantic schemas for APS REST API v1."""
from datetime import datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any, Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class EnvelopeResponse(BaseModel, Generic[T]):
    status: str = "success"
    data: Optional[T] = None
    meta: Optional[Dict[str, Any]] = None
    errors: List[str] = Field(default_factory=list)


class WatchItemCreate(BaseModel):
    label: str = Field(..., json_schema_extra={"example": "Minyak Goreng Bimoli 2 Liter"})
    marketplace_slug: str = Field(..., json_schema_extra={"example": "tokopedia"})
    keyword_or_url: str = Field(..., json_schema_extra={"example": "https://www.tokopedia.com/filma-official/filma-minyak-goreng-pouch-2l"})
    input_type: str = Field("URL", json_schema_extra={"example": "URL"})  # 'URL' or 'KEYWORD'
    frequency: str = Field("DAILY", json_schema_extra={"example": "DAILY"})
    schedule_time: str = Field("06:00:00", json_schema_extra={"example": "06:00:00"})
    unit_category: str = Field("LITER", json_schema_extra={"example": "LITER"})  # 'KG', 'LITER', 'PCS', 'GRAM'
    unit_quantity: Decimal = Field(Decimal("2.00"), json_schema_extra={"example": 2.00})


class WatchItemUpdate(BaseModel):
    label: Optional[str] = None
    is_active: Optional[bool] = None
    frequency: Optional[str] = None
    unit_category: Optional[str] = None
    unit_quantity: Optional[Decimal] = None


class WatchItemResponse(BaseModel):
    id: str
    label: str
    marketplace_slug: str
    marketplace_name: str
    input_type: str
    keyword_or_url: str
    frequency: str
    unit_category: str
    unit_quantity: float
    is_active: bool
    latest_price: Optional[float] = None
    latest_price_per_unit: Optional[float] = None
    last_scraped_at: Optional[datetime] = None
    created_at: datetime


class ScrapeResultResponse(BaseModel):
    id: str
    watch_item_id: str
    marketplace_slug: str
    product_name: str
    brand: Optional[str] = None
    price_current: float
    price_original: Optional[float] = None
    discount_pct: float
    price_per_unit: Optional[float] = None
    unit_category: Optional[str] = None
    units_sold: int
    rating: float
    review_count: int
    store_name: Optional[str] = None
    store_city: Optional[str] = None
    store_type: Optional[str] = None
    product_url: str
    is_anomalous: bool
    anomaly_reason: Optional[str] = None
    scraped_at: datetime


class BulkSearchRequest(BaseModel):
    keyword: str = Field(..., json_schema_extra={"example": "Beras Murah"})
    limit: int = Field(30, ge=1, le=500, json_schema_extra={"example": 30})
    marketplaces: List[str] = Field(default_factory=lambda: ["tokopedia", "shopee"])
    must_include: Optional[List[str]] = Field(default_factory=list)
    exclude_words: Optional[List[str]] = Field(default_factory=list)
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    target_unit: Optional[str] = None
    sort_by: Optional[str] = "relevance"
    store_cities: Optional[List[str]] = Field(default_factory=list)
    merchant_types: Optional[List[str]] = Field(default_factory=list)
    min_rating: Optional[float] = None
    only_discount: Optional[bool] = False
    only_in_stock: Optional[bool] = False
    hide_sachet: Optional[bool] = False
    compare_own_product_id: Optional[str] = None
    research_name: Optional[str] = None


# =============================================================================
# TAHAP 1 SCHEMAS: OWN PRODUCTS, MAPPINGS, RESEARCH RUNS & SALES SUMMARY
# =============================================================================
class OwnProductCreate(BaseModel):
    sku: str = Field(..., json_schema_extra={"example": "SKU-KOPI-ARABIKA-100G"})
    name: str = Field(..., json_schema_extra={"example": "Kopi Arabika Gayo Single Origin 100g"})
    brand: Optional[str] = "Jalanin Web"
    category: Optional[str] = "Kopi & Minuman"
    unit_category: str = Field("KG", json_schema_extra={"example": "KG"})
    unit_quantity: Decimal = Field(Decimal("0.10"), json_schema_extra={"example": 0.10})
    cost_price: Optional[Decimal] = Field(None, json_schema_extra={"example": 35000.00})
    target_price: Decimal = Field(..., json_schema_extra={"example": 49000.00})
    min_margin_pct: Optional[Decimal] = Field(Decimal("15.00"), json_schema_extra={"example": 15.00})


class OwnProductUpdate(BaseModel):
    name: Optional[str] = None
    brand: Optional[str] = None
    category: Optional[str] = None
    unit_category: Optional[str] = None
    unit_quantity: Optional[Decimal] = None
    cost_price: Optional[Decimal] = None
    target_price: Optional[Decimal] = None
    min_margin_pct: Optional[Decimal] = None
    is_active: Optional[bool] = None


class OwnProductResponse(BaseModel):
    id: str
    sku: str
    name: str
    brand: str
    category: str
    unit_category: str
    unit_quantity: float
    cost_price: Optional[float] = None
    target_price: float
    target_price_per_unit: Optional[float] = None
    min_margin_pct: float
    is_active: bool
    mapping_count: int = 0
    created_at: datetime


class ProductMappingCreate(BaseModel):
    own_product_id: str
    marketplace_slug: str = "tokopedia"
    marketplace_url: str
    competitor_product_name: str
    competitor_store_name: Optional[str] = None
    notes: Optional[str] = None


class ProductMappingResponse(BaseModel):
    id: str
    own_product_id: str
    marketplace_slug: str
    marketplace_url: str
    competitor_product_name: str
    competitor_store_name: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class ResearchRunSaveRequest(BaseModel):
    name: Optional[str] = None
    keyword: str
    platforms: List[str] = Field(default_factory=lambda: ["tokopedia"])
    items: List[Dict[str, Any]] = Field(default_factory=list)


class ResearchRunResponse(BaseModel):
    id: str
    name: str
    keyword: str
    platforms: List[str]
    item_count: int
    min_price: Optional[float] = None
    avg_price: Optional[float] = None
    max_price: Optional[float] = None
    median_price: Optional[float] = None
    status: str
    created_at: datetime


# =============================================================================
# TAHAP 2 SCHEMAS: COMPETITORS, ALERTS, & DAILY SCHEDULER
# =============================================================================

class TrackedCompetitorCreate(BaseModel):
    store_name: str
    store_city: Optional[str] = None
    marketplace_slug: str = "tokopedia"
    store_url: Optional[str] = None
    store_tier: Optional[str] = "Power Merchant"
    notes: Optional[str] = None


class TrackedCompetitorResponse(BaseModel):
    id: str
    store_name: str
    store_city: Optional[str] = None
    marketplace_slug: str
    store_url: Optional[str] = None
    store_tier: Optional[str] = "Power Merchant"
    is_starred: bool
    notes: Optional[str] = None
    created_at: datetime


class AlertRuleCreate(BaseModel):
    rule_type: str
    target_own_product_id: Optional[str] = None
    threshold_pct: float = 5.0


class AlertRuleResponse(BaseModel):
    id: str
    rule_type: str
    target_own_product_id: Optional[str] = None
    threshold_pct: float
    is_active: bool
    created_at: datetime


class AlertEventResponse(BaseModel):
    id: str
    rule_type: str
    severity: str
    title: str
    message: str
    product_name: Optional[str] = None
    store_name: Optional[str] = None
    old_price: Optional[float] = None
    new_price: Optional[float] = None
    is_acknowledged: bool
    acknowledged_at: Optional[datetime] = None
    created_at: datetime


class ScheduleConfigUpdate(BaseModel):
    cron_time: Optional[str] = "06:00"
    is_active: Optional[bool] = True


class ScheduleConfigResponse(BaseModel):
    cron_time: str
    is_active: bool
    last_run_at: Optional[datetime] = None
    last_status: str
    last_items_scraped: int
    last_duration_sec: float
    log_summary: Optional[str] = None
