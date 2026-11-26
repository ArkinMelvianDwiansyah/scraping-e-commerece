import pytest
from fastapi.testclient import TestClient
from aps.web.app import app

@pytest.fixture(scope="module")
def client():
    return TestClient(app)

def test_competitors_api(client):
    # 1. List competitors
    res = client.get("/api/v1/competitors")
    assert res.status_code == 200
    data = res.json()["data"]
    assert isinstance(data, list)

    # 2. Toggle star for a competitor
    star_payload = {
        "store_name": "Toko Snack Sembako Krisna Jaya",
        "store_city": "Jakarta",
        "marketplace_slug": "tokopedia"
    }
    res_star = client.post("/api/v1/competitors/toggle-star", json=star_payload)
    assert res_star.status_code == 200
    assert "is_starred" in res_star.json()["data"]

    # 3. Get competitor profile detail
    res_prof = client.get("/api/v1/competitors/Toko%20Snack%20Sembako%20Krisna%20Jaya")
    assert res_prof.status_code == 200
    assert "products" in res_prof.json()["data"]

def test_alerts_api(client):
    # 1. Evaluate alerts
    res_eval = client.post("/api/v1/alerts/evaluate")
    assert res_eval.status_code == 200
    assert "alerts_evaluated" in res_eval.json()["data"]

    # 2. List alerts
    res_list = client.get("/api/v1/alerts")
    assert res_list.status_code == 200
    alerts = res_list.json()["data"]
    assert isinstance(alerts, list)

    if len(alerts) > 0:
        target_id = alerts[0]["id"]
        # 3. Acknowledge alert
        res_ack = client.patch(f"/api/v1/alerts/{target_id}/ack")
        assert res_ack.status_code == 200

        # 4. Delete alert
        res_del = client.delete(f"/api/v1/alerts/{target_id}")
        assert res_del.status_code == 200

def test_scheduler_api(client):
    # 1. Get config
    res_cfg = client.get("/api/v1/scheduler/config")
    assert res_cfg.status_code == 200
    cfg = res_cfg.json()["data"]
    assert "cron_time" in cfg
    assert "is_active" in cfg

    # 2. Update config
    res_upd = client.patch("/api/v1/scheduler/config", json={"cron_time": "06:00", "is_active": True})
    assert res_upd.status_code == 200
    assert res_upd.json()["data"]["is_active"] is True

    # 3. Trigger manual scrape run
    res_trig = client.post("/api/v1/scheduler/trigger")
    assert res_trig.status_code == 200
    data = res_trig.json()["data"]
    assert data["status"] == "SUCCESS"
    assert data["items_scraped"] >= 1

def test_new_pages_render(client):
    pages = [
        "/competitors",
        "/alerts",
        "/scheduler",
        "/analytics",
    ]
    for p in pages:
        res = client.get(p)
        assert res.status_code == 200
        assert "<!DOCTYPE html>" in res.text or "<html" in res.text


def test_analytics_overview_endpoint(client):
    for src in ("all", "research", "watch"):
        res = client.get(f"/api/v1/analytics/overview?source={src}&period=all")
        assert res.status_code == 200
        body = res.json()
        assert body["status"] == "success"
        data = body["data"]
        for key in ("filters", "summary", "competitors_chart", "c4_series", "c6_scatter", "c8_cities"):
            assert key in data
        assert "mid_x" in data["c6_scatter"] and "mid_y" in data["c6_scatter"]

