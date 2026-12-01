"""Calculation, break-even, and CSV/PDF export REST API routes."""

from flask import Blueprint, Response, jsonify, request

from database.db import db
from database.models import Analysis, Product
from services.calculation_engine import run_lca_comparison
from services.export_service import generate_csv_export, generate_pdf_export
from services.validation import ValidationError

calculations_bp = Blueprint("calculations", __name__, url_prefix="/api")


def _resolve_product_pair(payload: dict):
    """Resolve single-use and reusable Product objects from IDs or category."""
    su_id = payload.get("single_use_product_id")
    re_id = payload.get("reusable_product_id")
    category = payload.get("category")

    su_prod = db.session.get(Product, int(su_id)) if su_id else None
    re_prod = db.session.get(Product, int(re_id)) if re_id else None

    if not su_prod and category:
        su_prod = Product.query.filter_by(category=category, product_type="single_use").first()
    if not re_prod and category:
        re_prod = Product.query.filter_by(category=category, product_type="reusable").first()

    if not su_prod or not re_prod:
        return None, None, "Could not locate both single-use and reusable products for comparison."

    return su_prod, re_prod, None


@calculations_bp.route("/analyze", methods=["POST"])
def analyze_products():
    """Run full LCA calculation and optionally persist to Analysis history."""
    payload = request.get_json(silent=True) or {}
    su_prod, re_prod, err = _resolve_product_pair(payload)
    if err:
        return jsonify({"error": err}), 404

    assumptions = payload.get("assumptions") or payload
    save_history = payload.get("save", True)

    result = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), assumptions)

    analysis_id = None
    if save_history:
        analysis = Analysis(
            product_category=re_prod.category,
            single_use_product_id=su_prod.id,
            reusable_product_id=re_prod.id,
            assumptions_json=result["assumptions"],
            results_json=result,
        )
        db.session.add(analysis)
        db.session.commit()
        analysis_id = analysis.id

    result["analysis_id"] = analysis_id
    return jsonify(result), 200


@calculations_bp.route("/analyses/<int:analysis_id>", methods=["GET"])
def get_analysis(analysis_id: int):
    """Retrieve a saved analysis record by ID."""
    analysis = db.session.get(Analysis, analysis_id)
    if not analysis:
        return jsonify({"error": f"Analysis {analysis_id} not found."}), 404
    return jsonify({"analysis": analysis.to_dict()}), 200


@calculations_bp.route("/break-even", methods=["POST"])
def calculate_break_even():
    """Return break-even metrics and cumulative curves for the given assumptions."""
    payload = request.get_json(silent=True) or {}
    su_prod, re_prod, err = _resolve_product_pair(payload)
    if err:
        return jsonify({"error": err}), 404

    assumptions = payload.get("assumptions") or payload
    result = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), assumptions)

    return jsonify(
        {
            "single_use_product": result["single_use_product"],
            "reusable_product": result["reusable_product"],
            "assumptions": result["assumptions"],
            "break_even": result["break_even"],
            "economic_break_even": result["cost"]["economic_break_even"],
        }
    ), 200


def _build_export_result():
    """Resolve an analysis result from analysis_id or query parameters."""
    analysis_id = request.args.get("analysis_id")
    if analysis_id:
        try:
            analysis = db.session.get(Analysis, int(analysis_id))
        except ValueError as exc:
            raise ValidationError("'analysis_id' must be an integer.", "analysis_id") from exc
        if not analysis:
            return None, ("Analysis record not found.", 404)
        return analysis.results_json, None

    category = request.args.get("category", "shopping_bags")
    su_id = request.args.get("single_use_product_id")
    re_id = request.args.get("reusable_product_id")
    su_prod, re_prod, err = _resolve_product_pair(
        {
            "category": category,
            "single_use_product_id": su_id,
            "reusable_product_id": re_id,
        }
    )
    if err:
        return None, (err, 404)

    raw_assumptions = {}
    for key in (
        "expected_uses",
        "reusable_lifetime",
        "washing_frequency",
        "washing_method",
        "water_per_wash",
        "energy_per_wash",
        "cost_per_wash",
        "disposal_method",
        "litter_leakage_pct",
        "single_use_cost",
        "reusable_cost",
        "scenario_tier",
    ):
        if key in request.args and request.args.get(key) != "":
            raw_assumptions[key] = request.args.get(key)

    if "washing_enabled" in request.args:
        raw_assumptions["washing_enabled"] = (
            request.args.get("washing_enabled", "true").lower() == "true"
        )

    result = run_lca_comparison(su_prod.to_dict(), re_prod.to_dict(), raw_assumptions)
    return result, None


@calculations_bp.route("/export/csv", methods=["GET", "POST"])
def export_csv():
    """Export calculated LCA results as downloadable CSV."""
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        su_prod, re_prod, err = _resolve_product_pair(payload)
        if err:
            return jsonify({"error": err}), 404
        result = run_lca_comparison(
            su_prod.to_dict(), re_prod.to_dict(), payload.get("assumptions") or payload
        )
    else:
        result, err_tuple = _build_export_result()
        if err_tuple:
            return jsonify({"error": err_tuple[0]}), err_tuple[1]

    csv_content = generate_csv_export(result)
    return Response(
        csv_content,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=ecoloop_lca_report.csv"
        },
    )


@calculations_bp.route("/export/pdf", methods=["GET", "POST"])
def export_pdf():
    """Export calculated LCA results as downloadable ReportLab PDF."""
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        su_prod, re_prod, err = _resolve_product_pair(payload)
        if err:
            return jsonify({"error": err}), 404
        result = run_lca_comparison(
            su_prod.to_dict(), re_prod.to_dict(), payload.get("assumptions") or payload
        )
    else:
        result, err_tuple = _build_export_result()
        if err_tuple:
            return jsonify({"error": err_tuple[0]}), err_tuple[1]

    pdf_bytes = generate_pdf_export(result)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={
            "Content-Disposition": "attachment; filename=ecoloop_lca_report.pdf"
        },
    )
