"""API integration tests for EcoLoop endpoints, database seeding, and exports."""

from database.models import EnvironmentalDataset, Product, Reference, Scenario


def test_database_seeded_and_health(client, app):
    with app.app_context():
        assert Product.query.count() == 8
        assert EnvironmentalDataset.query.count() == 16
        assert Reference.query.count() == 5
        assert Scenario.query.count() >= 6

    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_pages_render_successfully(client):
    for route in ("/", "/dashboard", "/analyzer", "/scenarios", "/evidence", "/methodology", "/about"):
        res = client.get(route)
        assert res.status_code == 200, f"Route {route} failed"


def test_product_crud_api(client):
    list_res = client.get("/api/products")
    assert list_res.status_code == 200
    assert list_res.get_json()["count"] == 8

    create_res = client.post(
        "/api/products",
        json={
            "name": "Jute Reusable Bag",
            "category": "shopping_bags",
            "material": "Natural Jute",
            "product_type": "reusable",
            "purchase_cost": 95.0,
        },
    )
    assert create_res.status_code == 201
    prod_id = create_res.get_json()["product"]["id"]

    upd_res = client.put(f"/api/products/{prod_id}", json={"purchase_cost": 105.0})
    assert upd_res.status_code == 200
    assert upd_res.get_json()["product"]["purchase_cost"] == 105.0

    del_res = client.delete(f"/api/products/{prod_id}")
    assert del_res.status_code == 200


def test_dashboard_summary_and_analyze_api(client):
    dash = client.get("/api/dashboard/summary?category=drinking_bottles&metric=energy")
    assert dash.status_code == 200
    payload = dash.get_json()
    assert "kpis" in payload
    assert len(payload["comparison_bars"]) == 4

    analyze = client.post(
        "/api/analyze",
        json={
            "category": "shopping_bags",
            "assumptions": {
                "expected_uses": 120,
                "washing_method": "hand",
                "washing_frequency": 0.2,
                "water_per_wash": 1.0,
                "energy_per_wash": 0.05,
                "disposal_method": "recycling",
                "litter_leakage_pct": 2.0,
            },
        },
    )
    assert analyze.status_code == 200
    data = analyze.get_json()
    assert data["analysis_id"] is not None
    assert data["break_even"]["carbon"]["break_even_uses"] is not None


def test_csv_and_pdf_exports(client):
    csv_res = client.get("/api/export/csv?category=shopping_bags&expected_uses=80")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    assert b"EcoLoop" in csv_res.data
    assert b"Carbon Emissions" in csv_res.data

    pdf_res = client.get("/api/export/pdf?category=drinking_bottles&expected_uses=150")
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.content_type
    assert pdf_res.data.startswith(b"%PDF")


def test_evidence_crud_and_csv_import(client):
    ev_list = client.get("/api/evidence?impact_category=carbon")
    assert ev_list.status_code == 200
    assert ev_list.get_json()["count"] >= 4

    imp = client.post(
        "/api/evidence/import",
        json={
            "csv_text": (
                "product_name,impact_category,low_value,typical_value,high_value,unit,source_name,is_illustrative\n"
                "Reusable Cotton Bag,carbon,1.4,2.0,3.1,kg CO2e / bag,Custom CSV Study,true"
            )
        },
    )
    assert imp.status_code == 201
    assert imp.get_json()["imported_count"] == 1


def test_api_error_responses(client):
    bad_analyze = client.post(
        "/api/analyze",
        json={"category": "shopping_bags", "assumptions": {"expected_uses": -5}},
    )
    assert bad_analyze.status_code == 400
    assert "error" in bad_analyze.get_json()

    missing_prod = client.get("/api/products/999999")
    assert missing_prod.status_code == 404
    assert "error" in missing_prod.get_json()
