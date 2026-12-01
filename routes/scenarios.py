"""Scenario CRUD and side-by-side comparison API routes."""

from flask import Blueprint, jsonify, request

from database.db import db
from database.models import Product, Scenario
from services.calculation_engine import run_lca_comparison
from services.scenario_engine import compare_scenarios

scenarios_bp = Blueprint("scenarios", __name__, url_prefix="/api/scenarios")


def _pair_for_category(category: str, product_id: int | None = None):
    su_prod = Product.query.filter_by(category=category, product_type="single_use").first()
    re_prod = (
        db.session.get(Product, product_id)
        if product_id
        else Product.query.filter_by(category=category, product_type="reusable").first()
    )
    if re_prod and re_prod.product_type != "reusable":
        re_prod = Product.query.filter_by(category=category, product_type="reusable").first()
    return su_prod, re_prod


@scenarios_bp.route("", methods=["GET"])
def list_scenarios():
    category = request.args.get("category")
    query = Scenario.query
    if category:
        query = query.filter_by(category=category.strip())
    items = [s.to_dict() for s in query.order_by(Scenario.updated_at.desc()).all()]
    return jsonify({"scenarios": items, "count": len(items)}), 200


@scenarios_bp.route("", methods=["POST"])
def create_scenario():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    if not name:
        return jsonify({"error": "Scenario 'name' is required."}), 400

    category = str(data.get("category", "shopping_bags")).strip()
    product_id = data.get("product_id")
    su_prod, re_prod = _pair_for_category(category, product_id)
    if not su_prod or not re_prod:
        return jsonify({"error": f"No product pair found for category '{category}'."}), 404

    assumptions = data.get("assumptions") or {}
    results = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), assumptions)

    scenario = Scenario(
        name=name,
        description=str(data.get("description", "")).strip(),
        category=category,
        product_id=re_prod.id,
        assumptions_json=results["assumptions"],
        results_json=results,
    )
    db.session.add(scenario)
    db.session.commit()
    return jsonify({"scenario": scenario.to_dict(), "message": "Scenario saved."}), 201


@scenarios_bp.route("/<int:scenario_id>", methods=["GET"])
def get_scenario(scenario_id: int):
    scenario = db.session.get(Scenario, scenario_id)
    if not scenario:
        return jsonify({"error": f"Scenario {scenario_id} not found."}), 404
    return jsonify({"scenario": scenario.to_dict()}), 200


@scenarios_bp.route("/<int:scenario_id>", methods=["PUT"])
def update_scenario(scenario_id: int):
    scenario = db.session.get(Scenario, scenario_id)
    if not scenario:
        return jsonify({"error": f"Scenario {scenario_id} not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data:
        name = str(data["name"]).strip()
        if not name:
            return jsonify({"error": "Scenario 'name' cannot be empty."}), 400
        scenario.name = name

    if "description" in data:
        scenario.description = str(data["description"]).strip()

    if "category" in data and data["category"]:
        scenario.category = str(data["category"]).strip()

    if "product_id" in data and data["product_id"]:
        scenario.product_id = int(data["product_id"])

    merged_assumptions = dict(scenario.assumptions_json or {})
    if isinstance(data.get("assumptions"), dict):
        merged_assumptions.update(data["assumptions"])

    su_prod, re_prod = _pair_for_category(scenario.category, scenario.product_id)
    if not su_prod or not re_prod:
        return jsonify({"error": f"No product pair found for category '{scenario.category}'."}), 404

    results = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), merged_assumptions)
    scenario.assumptions_json = results["assumptions"]
    scenario.results_json = results
    db.session.commit()

    return jsonify({"scenario": scenario.to_dict(), "message": "Scenario updated."}), 200


@scenarios_bp.route("/<int:scenario_id>", methods=["DELETE"])
def delete_scenario(scenario_id: int):
    scenario = db.session.get(Scenario, scenario_id)
    if not scenario:
        return jsonify({"error": f"Scenario {scenario_id} not found."}), 404

    db.session.delete(scenario)
    db.session.commit()
    return jsonify({"message": "Scenario deleted."}), 200


@scenarios_bp.route("/compare", methods=["POST"])
def compare_scenarios_endpoint():
    """Compare either saved scenario IDs or custom scenario definitions using one functional unit."""
    payload = request.get_json(silent=True) or {}
    category = str(payload.get("category", "shopping_bags")).strip()
    standardized_uses = payload.get("standardized_uses")
    if standardized_uses is not None:
        try:
            standardized_uses = int(standardized_uses)
            if standardized_uses < 1:
                return jsonify({"error": "'standardized_uses' must be >= 1."}), 400
        except (TypeError, ValueError):
            return jsonify({"error": "'standardized_uses' must be an integer."}), 400

    su_prod, re_prod = _pair_for_category(category)
    if not su_prod or not re_prod:
        return jsonify({"error": f"No product pair found for category '{category}'."}), 404

    scenario_items = []
    scenario_ids = payload.get("scenario_ids")
    custom_scenarios = payload.get("scenarios")

    if isinstance(custom_scenarios, list) and custom_scenarios:
        scenario_items = custom_scenarios
    elif isinstance(scenario_ids, list) and scenario_ids:
        for sid in scenario_ids:
            sc = db.session.get(Scenario, int(sid))
            if sc:
                scenario_items.append(
                    {
                        "id": sc.id,
                        "name": sc.name,
                        "description": sc.description,
                        "assumptions": sc.assumptions_json,
                    }
                )
    else:
        # Compare all saved scenarios for the category
        saved = Scenario.query.filter_by(category=category).order_by(Scenario.id.asc()).all()
        scenario_items = [
            {
                "id": sc.id,
                "name": sc.name,
                "description": sc.description,
                "assumptions": sc.assumptions_json,
            }
            for sc in saved
        ]

    if not scenario_items:
        return jsonify({"error": "No scenarios provided or found to compare."}), 400

    comparison = compare_scenarios(
        su_prod.to_dict(),
        re_prod.to_dict(),
        scenario_items,
        standardized_uses=standardized_uses,
    )
    return jsonify(comparison), 200
