"""Test suite for ScraperEngine 5-Stage Pipeline (PRD 04)."""
import pytest
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aps.database.connection import init_db, async_session_maker
from aps.database.models import WatchItem, Marketplace, User, ScrapeResult, PriceHistory
from aps.scraper.core.engine import ScraperEngine
from aps.scraper.core.factory import AdapterFactory

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "tokopedia"


@pytest.mark.anyio
async def test_engine_5_stage_pipeline_with_fixture():
    await init_db()

    # Read real HTML fixture
    fixture_html = (FIXTURES_DIR / "pdp_live_bimoli.html").read_text(encoding="utf-8")

    async with async_session_maker() as session:
        user = (await session.execute(select_user())).scalars().first()
        mp = (await session.execute(select_marketplace("tokopedia"))).scalars().first()

        import uuid
        item = WatchItem(
            user_id=user.id,
            marketplace_id=mp.id,
            label="Bimoli 2L Fixture Pipeline Test",
            keyword_or_url=f"https://www.tokopedia.com/toko-sembako-mikki/bimoli-2l-{uuid.uuid4().hex[:6]}",
            unit_category="LITER",
            unit_quantity=Decimal("2.00"),
        )
        session.add(item)
        await session.commit()
        await session.refresh(item)
        item_id = item.id

    # Mock adapter fetch to return real HTML fixture
    adapter = AdapterFactory.get_adapter("tokopedia")
    with patch.object(adapter, "fetch", new=AsyncMock(return_value=fixture_html)):
        engine = ScraperEngine()
        success, result, err = await engine.execute_job(watch_item_id=item_id, trigger_type="TEST_FIXTURE")

        assert success is True, f"Pipeline execution failed: {err}"
        assert result is not None
        assert "BIMOLI 2 LITER" in result.product_name
        assert result.price_current == Decimal("66990.00")
        assert result.stock_status == "IN_STOCK"
        assert result.raw_snapshot_path is not None
        assert Path(result.raw_snapshot_path).exists()


def select_user():
    from sqlalchemy import select
    return select(User)


def select_marketplace(slug: str):
    from sqlalchemy import select
    return select(Marketplace).where(Marketplace.slug == slug)
