"""Scraper Core Engine - 5-Stage Pipeline Orchestrator.
Pipeline: 1. Fetch -> 2. Parse -> 3. Validate -> 4. Normalize -> 5. Persist (DB & Disk Snapshot).
"""
import gzip
import json
import logging
import time
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Optional, Dict, Any, Tuple

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from aps.config.settings import settings
from aps.database.connection import async_session_maker
from aps.database.models import (
    WatchItem,
    ScrapeJob,
    ScrapeResult,
    PriceHistory,
    Marketplace,
)
from aps.scraper.core.factory import AdapterFactory
from aps.scraper.core.models import ScrapedProduct
from aps.scraper.core.validator import ProductValidator

logger = logging.getLogger("aps.scraper.engine")


class ScraperEngine:
    """Core extraction engine executing the 5-stage pipeline."""

    def __init__(self, session_maker=None):
        self.session_maker = session_maker or async_session_maker
        self.snapshots_base_dir = settings.snapshots_dir

    def _save_raw_snapshot(self, job_id: str, content: str, extension: str = "html") -> Path:
        """Stage 1.b: Save raw unparsed HTML/JSON snapshot for forensics & auditability."""
        date_folder = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        target_dir = self.snapshots_base_dir / date_folder
        target_dir.mkdir(parents=True, exist_ok=True)

        snapshot_file = target_dir / f"job_{job_id}.{extension}.gz"
        with gzip.open(snapshot_file, "wt", encoding="utf-8") as f:
            f.write(content)
        return snapshot_file

    async def _calculate_7day_moving_avg(
        self, session: AsyncSession, watch_item_id: str
    ) -> Optional[Decimal]:
        """Compute moving average price over the last 7 days for anomaly checking."""
        seven_days_ago = datetime.now(timezone.utc) - timedelta(days=7)
        stmt = (
            select(func.avg(PriceHistory.price))
            .where(
                PriceHistory.watch_item_id == watch_item_id,
                PriceHistory.recorded_at >= seven_days_ago,
                PriceHistory.is_anomalous == False,
            )
        )
        res = await session.execute(stmt)
        val = res.scalar()
        return Decimal(str(val)) if val is not None else None

    async def execute_job(
        self,
        watch_item_id: str,
        trigger_type: str = "MANUAL_WEB",
        worker_node: str = "worker-core",
    ) -> Tuple[bool, Optional[ScrapeResult], Optional[str]]:
        """Execute a full 5-stage scraping cycle for a specific WatchItem."""
        start_time = time.time()
        now_utc = datetime.now(timezone.utc)
        today_str = now_utc.strftime("%Y-%m-%d")
        idempotency_key = f"{watch_item_id}_{trigger_type}_{today_str}_{int(time.time())}"

        async with self.session_maker() as session:
            # Load watch item with marketplace
            stmt = select(WatchItem).where(WatchItem.id == watch_item_id)
            res = await session.execute(stmt)
            watch_item = res.scalars().first()
            if not watch_item:
                return False, None, f"WatchItem dengan ID {watch_item_id} tidak ditemukan."

            # Load marketplace
            mp_stmt = select(Marketplace).where(Marketplace.id == watch_item.marketplace_id)
            mp_res = await session.execute(mp_stmt)
            marketplace = mp_res.scalars().first()
            if not marketplace:
                return False, None, "Marketplace tidak valid."

            # Create ScrapeJob record
            job = ScrapeJob(
                watch_item_id=watch_item.id,
                idempotency_key=idempotency_key,
                trigger_type=trigger_type,
                status="RUNNING",
                started_at=now_utc,
                worker_node=worker_node,
            )
            session.add(job)
            await session.commit()
            await session.refresh(job)

            try:
                # -------------------------------------------------------------
                # STAGE 1 & 2: FETCH + PARSE (URL atau KEYWORD WatchItem)
                # -------------------------------------------------------------
                adapter = AdapterFactory.get_adapter(marketplace.slug)
                target_url = watch_item.keyword_or_url

                if not adapter.is_url(target_url) and hasattr(adapter, "search_bulk"):
                    items = await adapter.search_bulk(target_url, limit=1)
                    if not items:
                        raise ValueError(
                            f"Produk tidak ditemukan di {marketplace.name} untuk kata kunci '{target_url}'."
                        )
                    top = items[0]
                    raw_content = json.dumps(top, ensure_ascii=False)
                    snapshot_path = self._save_raw_snapshot(job.id, raw_content, extension="json")
                    resolved_url = top.get("product_url") or target_url
                    target_url = resolved_url

                    orig_val = None
                    if top.get("original_price"):
                        digits = "".join(ch for ch in str(top["original_price"]) if ch.isdigit())
                        if digits:
                            orig_val = Decimal(digits)

                    scraped_prod = ScrapedProduct(
                        product_name=top.get("name") or watch_item.label,
                        price_current=Decimal(str(top.get("price_current") or 0)),
                        product_url=resolved_url,
                        marketplace_slug=marketplace.slug,
                        platform_product_id=str(top.get("id") or "") or None,
                        category_breadcrumb=[top.get("category_breadcrumb") or "Komoditas"],
                        specifications={
                            "unit_quantity": float(top.get("unit_quantity") or 1.0),
                            "unit_category": str(top.get("unit_category") or "PCS"),
                        },
                        image_urls=[top["image_url"]] if top.get("image_url") else [],
                        price_original=orig_val,
                        discount_pct=Decimal(str(top.get("discount_pct") or 0)),
                        units_sold=int(top.get("units_sold") or 0),
                        rating=Decimal(str(top.get("rating") or 0)),
                        review_count=int(top.get("review_count") or 0),
                        store_name=top.get("store_name") or "Merchant",
                        store_city=top.get("store_city") or "Indonesia",
                        store_type=top.get("store_type") or "Merchant",
                    )
                else:
                    raw_content = await adapter.fetch(target_url)
                    if not raw_content:
                        raise ValueError(f"Fetcher mengembalikan konten kosong dari target {target_url}")

                    ext = "json" if raw_content.strip().startswith("{") else "html"
                    snapshot_path = self._save_raw_snapshot(job.id, raw_content, extension=ext)
                    scraped_prod = adapter.parse(raw_content, target_url)

                # -------------------------------------------------------------
                # STAGE 3: VALIDATE & ANOMALY DETECTION
                # -------------------------------------------------------------
                is_valid_price, price_err = ProductValidator.validate_price(scraped_prod)
                if not is_valid_price:
                    raise ValueError(price_err or "Harga produk tidak valid (Rp 0 atau kosong).")

                # Anomaly check
                moving_avg = await self._calculate_7day_moving_avg(session, watch_item.id)
                is_anomalous, anomaly_reason, anomaly_tier = ProductValidator.check_anomaly(
                    scraped_prod.price_current, moving_avg
                )

                # -------------------------------------------------------------
                # STAGE 4: NORMALIZE
                # -------------------------------------------------------------
                unit_cat = watch_item.unit_category or scraped_prod.specifications.get("unit_category", "PCS")
                unit_qty = watch_item.unit_quantity or Decimal(str(scraped_prod.specifications.get("unit_quantity", 1.0)))
                if unit_qty <= 0:
                    unit_qty = Decimal("1.00")

                price_per_unit = scraped_prod.price_current / unit_qty

                # -------------------------------------------------------------
                # STAGE 5: PERSIST (TRANSACTIONAL WRITE)
                # -------------------------------------------------------------
                duration_ms = int((time.time() - start_time) * 1000)

                # 5.a Create scrape_result
                result = ScrapeResult(
                    job_id=job.id,
                    watch_item_id=watch_item.id,
                    marketplace_id=marketplace.id,
                    platform_product_id=scraped_prod.platform_product_id,
                    platform_shop_id=scraped_prod.platform_shop_id,
                    product_name=scraped_prod.product_name,
                    brand=scraped_prod.brand,
                    category_breadcrumb=scraped_prod.category_breadcrumb,
                    specifications=scraped_prod.specifications,
                    description_text=scraped_prod.description_text,
                    image_urls=scraped_prod.image_urls,
                    price_current=scraped_prod.price_current,
                    price_original=scraped_prod.price_original,
                    discount_pct=scraped_prod.discount_pct,
                    price_min_variant=scraped_prod.price_min_variant,
                    price_max_variant=scraped_prod.price_max_variant,
                    variants_data=scraped_prod.variants_data,
                    wholesale_tiers=scraped_prod.wholesale_tiers,
                    promo_labels=scraped_prod.promo_labels,
                    is_flash_sale=scraped_prod.is_flash_sale,
                    units_sold=scraped_prod.units_sold,
                    rating=scraped_prod.rating,
                    review_count=scraped_prod.review_count,
                    rating_distribution=scraped_prod.rating_distribution,
                    top_negative_reviews=scraped_prod.top_negative_reviews,
                    wishlist_count=scraped_prod.wishlist_count,
                    stock_status=scraped_prod.stock_status,
                    stock_quantity=scraped_prod.stock_quantity,
                    min_order_qty=scraped_prod.min_order_qty,
                    max_order_qty=scraped_prod.max_order_qty,
                    store_name=scraped_prod.store_name,
                    store_url=scraped_prod.store_url,
                    store_city=scraped_prod.store_city,
                    store_type=scraped_prod.store_type,
                    store_rating=scraped_prod.store_rating,
                    store_joined_date=scraped_prod.store_joined_date,
                    response_rate=scraped_prod.response_rate,
                    origin_city=scraped_prod.origin_city,
                    supported_couriers=scraped_prod.supported_couriers,
                    free_shipping_tag=scraped_prod.free_shipping_tag,
                    package_weight_gram=scraped_prod.package_weight_gram,
                    search_rank_position=scraped_prod.search_rank_position,
                    search_page_number=scraped_prod.search_page_number,
                    is_promoted_ad=scraped_prod.is_promoted_ad,
                    total_search_results=scraped_prod.total_search_results,
                    product_url=target_url,
                    raw_snapshot_path=str(snapshot_path),
                    is_anomalous=is_anomalous,
                    anomaly_reason=anomaly_reason,
                    scraped_at=now_utc,
                )
                session.add(result)
                await session.flush()

                # 5.b Create append-only price_history
                history = PriceHistory(
                    watch_item_id=watch_item.id,
                    scrape_result_id=result.id,
                    price=scraped_prod.price_current,
                    original_price=scraped_prod.price_original,
                    discount_pct=scraped_prod.discount_pct,
                    unit_category=unit_cat,
                    unit_quantity=unit_qty,
                    price_per_unit=price_per_unit,
                    is_anomalous=is_anomalous,
                    recorded_at=now_utc,
                )
                session.add(history)

                # 5.c Update scrape_jobs to SUCCESS
                job.status = "SUCCESS"
                job.finished_at = datetime.now(timezone.utc)
                job.duration_ms = duration_ms
                job.error_message = None

                await session.commit()
                await session.refresh(result)
                return True, result, None

            except Exception as e:
                duration_ms = int((time.time() - start_time) * 1000)
                job.status = "FAILED"
                job.finished_at = datetime.now(timezone.utc)
                job.duration_ms = duration_ms
                job.error_message = str(e)
                await session.commit()
                logger.error(f"ScrapeJob {job.id} failed: {e}", exc_info=True)
                return False, None, str(e)
