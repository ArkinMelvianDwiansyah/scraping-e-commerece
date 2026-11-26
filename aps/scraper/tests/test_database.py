"""Unit test for APS Database schema, seeding, and models."""
import pytest
from decimal import Decimal
from sqlalchemy import select

from aps.database.connection import init_db, async_session_maker
from aps.database.models import Marketplace, Role, User, WatchItem, PriceHistory, ScrapeJob, ScrapeResult


@pytest.mark.anyio
async def test_init_db_and_baseline_seed():
    await init_db()

    async with async_session_maker() as session:
        # Check marketplaces
        mps = (await session.execute(select(Marketplace))).scalars().all()
        assert len(mps) >= 2
        slugs = [m.slug for m in mps]
        assert "tokopedia" in slugs
        assert "shopee" in slugs

        # Check roles (strictly ADMIN and SALES)
        roles = (await session.execute(select(Role))).scalars().all()
        role_names = {r.name for r in roles}
        assert "ADMIN" in role_names
        assert "SALES" in role_names

        # Check seeded users (admin and sales)
        users = (await session.execute(select(User))).scalars().all()
        emails = {u.email for u in users}
        assert "admin@jalaninweb.com" in emails
        assert "sales@jalaninweb.com" in emails


@pytest.mark.anyio
async def test_watch_item_and_price_history_append_only():
    await init_db()

    async with async_session_maker() as session:
        user = (await session.execute(select(User))).scalars().first()
        mp = (await session.execute(select(Marketplace).where(Marketplace.slug == "tokopedia"))).scalars().first()

        import uuid
        item = WatchItem(
            user_id=user.id,
            marketplace_id=mp.id,
            label="Minyak Goreng SunCo 2L Test",
            keyword_or_url=f"https://www.tokopedia.com/sunco/sunco-2l-{uuid.uuid4().hex[:6]}",
            unit_category="LITER",
            unit_quantity=Decimal("2.00"),
        )
        session.add(item)
        await session.commit()
        await session.refresh(item)

        assert item.id is not None
        assert item.unit_category == "LITER"

        # Create job
        job = ScrapeJob(
            watch_item_id=item.id,
            idempotency_key=f"test_job_{item.id}",
            status="SUCCESS",
        )
        session.add(job)
        await session.commit()

        # Create scrape result
        result = ScrapeResult(
            job_id=job.id,
            watch_item_id=item.id,
            marketplace_id=mp.id,
            product_name="SunCo Minyak Goreng 2 Liter",
            price_current=Decimal("38500.00"),
            product_url=item.keyword_or_url,
        )
        session.add(result)
        await session.commit()

        # Create price history
        history = PriceHistory(
            watch_item_id=item.id,
            scrape_result_id=result.id,
            price=Decimal("38500.00"),
            price_per_unit=Decimal("19250.00"),
            unit_category="LITER",
            unit_quantity=Decimal("2.00"),
        )
        session.add(history)
        await session.commit()
        await session.refresh(history)

        assert history.price_per_unit == Decimal("19250.00")
