"""Tests for Scenario CRUD and standardized functional-unit scenario comparison."""


def test_scenario_crud_lifecycle(client):
    # Create
    create = client.post(
        "/api/scenarios",
        json={
            "name": "Campus Zero-Wash Bag",
            "description": "Cotton tote used dry for groceries",
            "category": "shopping_bags",
            "assumptions": {
                "expected_uses": 90,
                "washing_method": "none",
                "disposal_method": "recycling",
            },
        },
    )
    assert create.status_code == 201
    sc_id = create.get_json()["scenario"]["id"]

    # Read
    get_res = client.get(f"/api/scenarios/{sc_id}")
    assert get_res.status_code == 200
    assert get_res.get_json()["scenario"]["name"] == "Campus Zero-Wash Bag"

    # Update & Recalculate
    upd = client.put(
        f"/api/scenarios/{sc_id}",
        json={
            "name": "Campus Occasional Wash Bag",
            "assumptions": {"expected_uses": 140, "washing_method": "hand", "washing_frequency": 0.1},
        },
    )
    assert upd.status_code == 200
    assert upd.get_json()["scenario"]["assumptions"]["expected_uses"] == 140

    # Delete
    delete = client.delete(f"/api/scenarios/{sc_id}")
    assert delete.status_code == 200
    assert client.get(f"/api/scenarios/{sc_id}").status_code == 404


def test_scenario_compare_endpoint(client):
    res = client.post(
        "/api/scenarios/compare",
        json={"category": "shopping_bags", "standardized_uses": 120},
    )
    assert res.status_code == 200
    data = res.get_json()
    assert data["functional_unit"] == "120 equivalent product uses (standardized)"
    assert len(data["scenarios"]) >= 3
    for sc in data["scenarios"]:
        assert sc["assumptions"]["expected_uses"] == 120
        assert "carbon_reusable" in sc
        assert "cost_reusable" in sc
