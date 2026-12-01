"""Dashboard summary and page routes for EcoLoop."""

from datetime import datetime, timezone
from flask import Blueprint, jsonify, render_template, request

from database.models import Analysis, Product, Reference, Scenario
from services.calculation_engine import run_lca_comparison
from services.validation import ValidationError

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def landing_page():
    return render_template("index.html", active_page="home")


@dashboard_bp.route("/dashboard")
def dashboard_page():
    return render_template("dashboard.html", active_page="dashboard")


@dashboard_bp.route("/analyzer")
def analyzer_page():
    return render_template("analyzer.html", active_page="analyzer")


@dashboard_bp.route("/scenarios")
def scenarios_page():
    return render_template("scenarios.html", active_page="scenarios")


@dashboard_bp.route("/evidence")
def evidence_page():
    return render_template("evidence.html", active_page="evidence")


@dashboard_bp.route("/methodology")
def methodology_page():
    return render_template("methodology.html", active_page="methodology")


@dashboard_bp.route("/about")
def about_page():
    references = [r.to_dict() for r in Reference.query.order_by(Reference.publication_year.desc()).all()]
    return render_template("about.html", active_page="about", references=references)


@dashboard_bp.route("/api/health", methods=["GET"])
def health_check():
    return jsonify(
        {
            "status": "ok",
            "service": "EcoLoop LCA Engine",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "products_count": Product.query.count(),
            "scenarios_count": Scenario.query.count(),
        }
    ), 200


@dashboard_bp.route("/api/dashboard/summary", methods=["GET"])
def dashboard_summary():
    """Return calculated KPIs, chart datasets, recent analyses, and saved scenarios."""
    category = request.args.get("category", "shopping_bags").strip()
    metric = request.args.get("metric", "carbon").strip().lower()
    if metric not in {"carbon", "energy", "water"}:
        metric = "carbon"

    uses_param = request.args.get("uses")
    scenario_tier = request.args.get("tier", "typical").strip().lower()
    if scenario_tier not in {"low", "typical", "high"}:
        scenario_tier = "typical"

    products = Product.query.order_by(Product.id.asc()).all()
    if not products:
        return jsonify({"error": "No product datasets available."}), 404

    su_prod = Product.query.filter_by(category=category, product_type="single_use").first()
    re_prod = Product.query.filter_by(category=category, product_type="reusable").first()
    if not su_prod or not re_prod:
        su_prod = Product.query.filter_by(product_type="single_use").first()
        re_prod = Product.query.filter_by(product_type="reusable").first()

    if not su_prod or not re_prod:
        return jsonify({"error": "Required product pairs not found."}), 404

    assumptions = dict(re_prod.default_assumptions or {})
    assumptions["scenario_tier"] = scenario_tier
    if uses_param is not None:
        try:
            assumptions["expected_uses"] = int(uses_param)
        except ValueError as exc:
            raise ValidationError("'uses' query parameter must be an integer.", "uses") from exc

    active_result = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), assumptions)

    # Compute 4-product comparison across both categories at standardized 100 uses
    comparison_bars = []
    for cat_key in ("shopping_bags", "drinking_bottles"):
        c_su = Product.query.filter_by(category=cat_key, product_type="single_use").first()
        c_re = Product.query.filter_by(category=cat_key, product_type="reusable").first()
        if c_su and c_re:
            cat_assump = dict(c_re.default_assumptions or {})
            cat_assump["expected_uses"] = assumptions["expected_uses"]
            cat_assump["scenario_tier"] = scenario_tier
            cat_res = run_lca_comparison(c_su.to_dict(), c_re.to_dict(), cat_assump)
            comparison_bars.append(
                {
                    "label": c_su.name,
                    "short_label": "Plastic Bag" if cat_key == "shopping_bags" else "PET Bottle",
                    "category": cat_key,
                    "type": "single_use",
                    "carbon": cat_res["metrics"]["carbon"]["single_use"]["total"],
                    "energy": cat_res["metrics"]["energy"]["single_use"]["total"],
                    "water": cat_res["metrics"]["water"]["single_use"]["total"],
                }
            )
            comparison_bars.append(
                {
                    "label": c_re.name,
                    "short_label": "Cotton Bag" if cat_key == "shopping_bags" else "Steel Bottle",
                    "category": cat_key,
                    "type": "reusable",
                    "carbon": cat_res["metrics"]["carbon"]["reusable"]["total"],
                    "energy": cat_res["metrics"]["energy"]["reusable"]["total"],
                    "water": cat_res["metrics"]["water"]["reusable"]["total"],
                }
            )

    # Low / Typical / High scenario overview for active category
    scenario_overview = []
    for tier_name, tier_label in (("low", "Low Impact"), ("typical", "Typical"), ("high", "High Impact")):
        tier_assump = dict(assumptions)
        tier_assump["scenario_tier"] = tier_name
        if tier_name == "low":
            tier_assump["washing_frequency"] = max(0.0, float(assumptions.get("washing_frequency", 0.2)) * 0.5)
            tier_assump["disposal_method"] = "recycling"
        elif tier_name == "high":
            tier_assump["washing_frequency"] = min(2.0, max(0.2, float(assumptions.get("washing_frequency", 0.2)) * 2.0))
            tier_assump["disposal_method"] = "incineration"

        tier_res = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), tier_assump)
        scenario_overview.append(
            {
                "tier": tier_name,
                "label": tier_label,
                "single_use_carbon": tier_res["metrics"]["carbon"]["single_use"]["total"],
                "reusable_carbon": tier_res["metrics"]["carbon"]["reusable"]["total"],
                "single_use_energy": tier_res["metrics"]["energy"]["single_use"]["total"],
                "reusable_energy": tier_res["metrics"]["energy"]["reusable"]["total"],
                "single_use_water": tier_res["metrics"]["water"]["single_use"]["total"],
                "reusable_water": tier_res["metrics"]["water"]["reusable"]["total"],
                "carbon_break_even": tier_res["break_even"]["carbon"]["break_even_uses"],
            }
        )

    recent_analyses = [
        a.to_dict()
        for a in Analysis.query.order_by(Analysis.created_at.desc()).limit(6).all()
    ]
    saved_scenarios = [
        s.to_dict()
        for s in Scenario.query.order_by(Scenario.updated_at.desc()).limit(6).all()
    ]

    return jsonify(
        {
            "category": su_prod.category,
            "metric": metric,
            "scenario_tier": scenario_tier,
            "kpis": {
                "carbon_reusable_total": active_result["metrics"]["carbon"]["reusable"]["total"],
                "carbon_single_use_total": active_result["metrics"]["carbon"]["single_use"]["total"],
                "carbon_savings": active_result["metrics"]["carbon"]["savings"],
                "energy_reusable_total": active_result["metrics"]["energy"]["reusable"]["total"],
                "energy_single_use_total": active_result["metrics"]["energy"]["single_use"]["total"],
                "energy_savings": active_result["metrics"]["energy"]["savings"],
                "water_reusable_total": active_result["metrics"]["water"]["reusable"]["total"],
                "water_single_use_total": active_result["metrics"]["water"]["single_use"]["total"],
                "water_savings": active_result["metrics"]["water"]["savings"],
                "carbon_break_even_uses": active_result["break_even"]["carbon"]["break_even_uses"],
                "expected_uses": active_result["assumptions"]["expected_uses"],
            },
            "active_analysis": active_result,
            "comparison_bars": comparison_bars,
            "scenario_overview": scenario_overview,
            "recent_analyses": recent_analyses,
            "saved_scenarios": saved_scenarios,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
    ), 200
