import uuid
import pytest
from fastapi.testclient import TestClient
from aps.web.app import app

@pytest.fixture(scope="module")
def client():
    return TestClient(app)

def test_own_product_crud(client):
    # 1. Create Own Product with unique SKU
    unique_sku = f"SKU-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "sku": unique_sku,
        "name": "Kopi Arabika Spesial Jalanin Web 250g",
        "category": "Kopi",
        "unit_category": "KG",
        "unit_quantity": 0.25,
        "target_price": 55000,
        "cost_price": 35000,
        "min_margin_pct": 20.0
    }
    res = client.post("/api/v1/own-products", json=payload)
    assert res.status_code == 201
    data = res.json()["data"]
    prod_id = data["id"]
    assert data["sku"] == unique_sku

    # 2. List Own Products
    res = client.get("/api/v1/own-products")
    assert res.status_code == 200
    items = res.json()["data"]
    assert any(p["id"] == prod_id for p in items)

    # 3. Update Own Product
    res = client.patch(f"/api/v1/own-products/{prod_id}", json={"target_price": 58000})
    assert res.status_code == 200
    assert "berhasil diperbarui" in res.json()["data"]["message"]

    # Verify update persisted
    res_verify = client.get("/api/v1/own-products")
    updated_item = next(p for p in res_verify.json()["data"] if p["id"] == prod_id)
    assert updated_item["target_price"] == 58000

    # 4. Create Product Mapping for this SKU
    map_payload = {
        "own_product_id": prod_id,
        "marketplace_slug": "tokopedia",
        "competitor_product_name": "Kopi Arabika Kompetitor 250g",
        "competitor_store_name": "Toko Sebelah Coffee",
        "marketplace_url": "https://tokopedia.com/toko-sebelah/kopi-arabika-250g"
    }
    res_map = client.post("/api/v1/product-mappings", json=map_payload)
    assert res_map.status_code == 201
    map_id = res_map.json()["data"]["id"]

    # 5. List mappings
    res_maps = client.get(f"/api/v1/product-mappings?own_product_id={prod_id}")
    assert res_maps.status_code == 200
    assert len(res_maps.json()["data"]) >= 1

    # 6. Delete mapping and own product
    del_map = client.delete(f"/api/v1/product-mappings/{map_id}")
    assert del_map.status_code == 200

    del_prod = client.delete(f"/api/v1/own-products/{prod_id}")
    assert del_prod.status_code == 200

def test_research_runs_storage(client):
    # 1. Save a research run
    payload = {
        "keyword": "beras organik 5kg",
        "marketplace_slug": "tokopedia",
        "items": [
            {
                "product_name": "Beras Organik Ramos 5kg",
                "price": 85000,
                "price_current": 85000,
                "price_per_unit": 17000,
                "unit_category": "KG",
                "store_name": "Organik Mart",
                "store_city": "Jakarta",
                "rating": 4.9,
                "total_sold": 150
            },
            {
                "product_name": "Beras Merah Organik 5kg",
                "price": 95000,
                "price_current": 95000,
                "price_per_unit": 19000,
                "unit_category": "KG",
                "store_name": "Sehat Selalu",
                "store_city": "Surabaya",
                "rating": 5.0,
                "total_sold": 90
            }
        ]
    }
    res = client.post("/api/v1/research-runs", json=payload)
    assert res.status_code == 201
    run_id = res.json()["data"]["id"]
    assert bool(run_id)

    # 2. List research runs
    res_list = client.get("/api/v1/research-runs")
    assert res_list.status_code == 200
    assert len(res_list.json()["data"]) >= 1

    # 3. Get single research run with items
    res_single = client.get(f"/api/v1/research-runs/{run_id}")
    assert res_single.status_code == 200
    run_data = res_single.json()["data"]
    assert len(run_data["items"]) == 2
    assert run_data["median_price"] in (90000, 95000)

    # 4. Clean up research run
    del_res = client.delete(f"/api/v1/research-runs/{run_id}")
    assert del_res.status_code == 200

def test_sales_summary_endpoint(client):
    res = client.get("/api/v1/sales-summary")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "success"
    data = body["data"]
    assert "kpis" in data
    assert "actions" in data
    assert "c2_ranking" in data
    assert "c3_distribution" in data
    assert "c5_movers" in data

def test_all_html_templates_render(client):
    pages = [
        "/",
        "/dashboard",
        "/own-products",
        "/comparator",
        "/research-runs",
        "/analytics",
        "/watch-items",
        "/audit-trail",
        "/api-docs",
        "/tutorial",
    ]
    for page in pages:
        res = client.get(page)
        assert res.status_code == 200, f"Page {page} returned status {res.status_code}"
        assert "<!DOCTYPE html>" in res.text or "<html" in res.text
