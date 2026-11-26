"""Integration tests for FastAPI endpoints."""
import pytest
from httpx import ASGITransport, AsyncClient
from aps.web.app import app
from aps.database.connection import init_db


@pytest.mark.anyio
async def test_api_health():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["status"] == "healthy"
        assert data["data"]["database_connected"] is True


@pytest.mark.anyio
async def test_api_marketplaces():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/marketplaces")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        slugs = [m["slug"] for m in data["data"]]
        assert "tokopedia" in slugs


@pytest.mark.anyio
async def test_create_and_list_watch_items():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        payload = {
            "label": "Minyak Goreng Sania 2L",
            "marketplace_slug": "tokopedia",
            "keyword_or_url": "https://www.tokopedia.com/toko/sania-2l",
            "input_type": "URL",
            "frequency": "DAILY",
            "unit_category": "LITER",
            "unit_quantity": 2.0,
        }
        resp = await client.post("/api/v1/watch-items", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "success"
        item_id = data["data"]["id"]

        # List items
        list_resp = await client.get("/api/v1/watch-items")
        assert list_resp.status_code == 200
        list_data = list_resp.json()
        ids = [it["id"] for it in list_data["data"]]
        assert item_id in ids

        # Delete item
        del_resp = await client.delete(f"/api/v1/watch-items/{item_id}")
        assert del_resp.status_code == 200


@pytest.mark.anyio
async def test_export_csv():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/v1/export/csv")
        assert resp.status_code == 200
        assert resp.headers["content-type"].startswith("text/csv")
        content = resp.content.decode("utf-8-sig")
        assert "No,Platform" in content


@pytest.mark.anyio
async def test_shopee_settings_validation():
    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        status_resp = await client.get("/api/v1/settings/shopee-status")
        assert status_resp.status_code == 200
        status_json = status_resp.json()
        assert status_json["status"] == "success"
        assert "configured" in status_json["data"]

        # Reject bare guest token / dash SPC_EC
        bad_resp = await client.post("/api/v1/settings/shopee-cookie", json={"cookies": "B43YujGzKWP6kKUBnWsfw7gnpHSXQ0aP"})
        assert bad_resp.status_code == 200
        bad_json = bad_resp.json()
        assert bad_json["status"] == "error"

        bad_resp2 = await client.post("/api/v1/settings/shopee-cookie", json={"cookies": "SPC_EC=-; SPC_F=abc"})
        assert bad_resp2.status_code == 200
        assert bad_resp2.json()["status"] == "error"


def test_merge_cookies_safely_preserves_valid_tokens():
    from aps.web.shopee_qr_auth import _merge_cookies_safely

    merged = _merge_cookies_safely([
        {"name": "SPC_EC", "value": "v1-valid-long-cookie-token-1234567890"},
        {"name": "SPC_EC", "value": "-"},
        {"name": "SPC_U", "value": "-"},
        {"name": "SPC_U", "value": "55889911"},
    ])
    assert merged["SPC_EC"] == "v1-valid-long-cookie-token-1234567890"
    assert merged["SPC_U"] == "55889911"


@pytest.mark.anyio
async def test_auth_login_rbac_and_logout():
    from sqlalchemy import select
    from aps.database.connection import async_session_maker
    from aps.database.models import UserSession

    await init_db()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Unauthenticated browser request redirects to /login
        unauth_resp = await client.get("/dashboard", follow_redirects=False)
        assert unauth_resp.status_code == 302
        assert "/login" in unauth_resp.headers["location"]

        # 2. Invalid credentials return 401
        bad_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@jalaninweb.com", "password": "wrong-password"},
        )
        assert bad_login.status_code == 401
        assert bad_login.json()["status"] == "error"

        # 3. Admin login succeeds and grants access to Admin endpoints & pages
        admin_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "admin@jalaninweb.com", "password": "admin123", "remember_me": True},
        )
        assert admin_login.status_code == 200
        admin_data = admin_login.json()
        assert admin_data["status"] == "success"
        assert admin_data["data"]["user"]["role"] == "ADMIN"
        assert "aps_session" in client.cookies

        me_admin = await client.get("/api/v1/auth/me")
        assert me_admin.status_code == 200
        assert me_admin.json()["data"]["authenticated"] is True
        assert me_admin.json()["data"]["user"]["role"] == "ADMIN"

        db_status = await client.get("/api/v1/auth/db-status")
        assert db_status.status_code == 200
        status_payload = db_status.json()["data"]
        assert set(status_payload["roles"]) == {"ADMIN", "SALES"}
        emails = {u["email"] for u in status_payload["users"]}
        assert emails == {"admin@jalaninweb.com", "sales@jalaninweb.com"}

        sched_page_admin = await client.get("/scheduler", follow_redirects=False)
        assert sched_page_admin.status_code == 200

        tut_page_admin = await client.get("/tutorial", follow_redirects=False)
        assert tut_page_admin.status_code == 200
        assert "Panduan &amp; Tutorial" in tut_page_admin.text or "Panduan" in tut_page_admin.text

        # Verify active UserSession exists in DB
        async with async_session_maker() as session:
            active_rows = (
                await session.execute(
                    select(UserSession).where(UserSession.role_name == "ADMIN", UserSession.is_active == True)
                )
            ).scalars().all()
            assert len(active_rows) >= 1

        # Logout revokes session
        logout_resp = await client.post("/api/v1/auth/logout")
        assert logout_resp.status_code == 200
        me_after_logout = await client.get("/api/v1/auth/me")
        assert me_after_logout.json()["data"]["authenticated"] is False

        # 4. Sales login succeeds, sees shared workspace, but is blocked from Admin routes/endpoints
        sales_login = await client.post(
            "/api/v1/auth/login",
            json={"email": "sales@jalaninweb.com", "password": "sales123", "remember_me": False},
        )
        assert sales_login.status_code == 200
        assert sales_login.json()["data"]["user"]["role"] == "SALES"

        own_prods = await client.get("/api/v1/own-products")
        assert own_prods.status_code == 200

        tut_page_sales = await client.get("/tutorial", follow_redirects=False)
        assert tut_page_sales.status_code == 200

        db_status_sales = await client.get("/api/v1/auth/db-status")
        assert db_status_sales.status_code == 403

        sched_patch_sales = await client.patch("/api/v1/scheduler/config", json={"is_active": False})
        assert sched_patch_sales.status_code == 403

        sched_trigger_sales = await client.post("/api/v1/scheduler/trigger")
        assert sched_trigger_sales.status_code == 403

        sched_page_sales = await client.get("/scheduler", follow_redirects=False)
        assert sched_page_sales.status_code == 302
        assert sched_page_sales.headers["location"].startswith("/dashboard")

        await client.post("/api/v1/auth/logout")

