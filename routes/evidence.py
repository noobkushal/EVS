"""Evidence Library REST API routes (datasets, references, and CSV import)."""

import csv
import io
from flask import Blueprint, jsonify, request

from database.db import db
from database.models import EnvironmentalDataset, Product, Reference

evidence_bp = Blueprint("evidence", __name__, url_prefix="/api/evidence")


def _validate_dataset_payload(data: dict, partial: bool = False):
    if not isinstance(data, dict):
        return False, "Request body must be a JSON object."

    if not partial:
        required = [
            "product_id",
            "impact_category",
            "low_value",
            "typical_value",
            "high_value",
            "unit",
            "source_name",
            "data_quality",
        ]
        for field in required:
            if data.get(field) is None or data.get(field) == "":
                return False, f"Missing required field '{field}'."

    for num_field in ("low_value", "typical_value", "high_value"):
        if num_field in data and data[num_field] is not None:
            try:
                float(data[num_field])
            except (TypeError, ValueError):
                return False, f"'{num_field}' must be numeric."

    if "publication_year" in data and data["publication_year"] not in (None, ""):
        try:
            year = int(data["publication_year"])
            if year < 1950 or year > 2100:
                return False, "'publication_year' must be between 1950 and 2100."
        except (TypeError, ValueError):
            return False, "'publication_year' must be a valid integer."

    return True, None


@evidence_bp.route("", methods=["GET"])
def list_evidence():
    category = request.args.get("category", "").strip()
    material = request.args.get("material", "").strip().lower()
    indicator = request.args.get("impact_category", "").strip().lower()
    source = request.args.get("source", "").strip().lower()
    search = request.args.get("search", "").strip().lower()

    datasets = EnvironmentalDataset.query.join(Product).order_by(EnvironmentalDataset.id.asc()).all()
    filtered = []
    for ds in datasets:
        d = ds.to_dict()
        if category and d["category"] != category:
            continue
        if material and material not in (d["material"] or "").lower():
            continue
        if indicator and indicator != (d["impact_category"] or "").lower():
            continue
        if source and source not in (d["source_name"] or "").lower():
            continue
        if search:
            haystack = " ".join(
                [
                    str(d.get("product_name") or ""),
                    str(d.get("material") or ""),
                    str(d.get("impact_category") or ""),
                    str(d.get("source_name") or ""),
                    str(d.get("assumptions") or ""),
                    str(d.get("data_quality") or ""),
                ]
            ).lower()
            if search not in haystack:
                continue
        filtered.append(d)

    references = [r.to_dict() for r in Reference.query.order_by(Reference.publication_year.desc()).all()]
    return jsonify(
        {
            "datasets": filtered,
            "count": len(filtered),
            "references": references,
        }
    ), 200


@evidence_bp.route("", methods=["POST"])
def create_evidence():
    data = request.get_json(silent=True)
    ok, err = _validate_dataset_payload(data, partial=False)
    if not ok:
        return jsonify({"error": err}), 400

    product = db.session.get(Product, int(data["product_id"]))
    if not product:
        return jsonify({"error": f"Product {data['product_id']} not found."}), 404

    ds = EnvironmentalDataset(
        product_id=product.id,
        impact_category=str(data["impact_category"]).strip().lower(),
        low_value=float(data["low_value"]),
        typical_value=float(data["typical_value"]),
        high_value=float(data["high_value"]),
        unit=str(data["unit"]).strip(),
        source_name=str(data["source_name"]).strip(),
        source_url=str(data.get("source_url", "")).strip() or None,
        publication_year=int(data["publication_year"]) if data.get("publication_year") else None,
        page_number=str(data.get("page_number", "")).strip() or None,
        geographic_context=str(data.get("geographic_context", "")).strip() or None,
        assumptions=str(data.get("assumptions", "")).strip() or None,
        data_quality=str(data["data_quality"]).strip(),
        is_illustrative=bool(data.get("is_illustrative", False)),
    )
    db.session.add(ds)
    db.session.commit()
    return jsonify({"dataset": ds.to_dict(), "message": "Dataset added."}), 201


@evidence_bp.route("/<int:dataset_id>", methods=["PUT"])
def update_evidence(dataset_id: int):
    ds = db.session.get(EnvironmentalDataset, dataset_id)
    if not ds:
        return jsonify({"error": f"Dataset {dataset_id} not found."}), 404

    data = request.get_json(silent=True)
    ok, err = _validate_dataset_payload(data, partial=True)
    if not ok:
        return jsonify({"error": err}), 400

    if "product_id" in data and data["product_id"]:
        product = db.session.get(Product, int(data["product_id"]))
        if not product:
            return jsonify({"error": f"Product {data['product_id']} not found."}), 404
        ds.product_id = product.id

    for field in (
        "impact_category",
        "unit",
        "source_name",
        "source_url",
        "page_number",
        "geographic_context",
        "assumptions",
        "data_quality",
    ):
        if field in data:
            val = data[field]
            setattr(ds, field, str(val).strip() if val is not None and val != "" else None)

    for num_field in ("low_value", "typical_value", "high_value"):
        if num_field in data and data[num_field] is not None:
            setattr(ds, num_field, float(data[num_field]))

    if "publication_year" in data:
        ds.publication_year = int(data["publication_year"]) if data["publication_year"] else None

    if "is_illustrative" in data:
        ds.is_illustrative = bool(data["is_illustrative"])

    db.session.commit()
    return jsonify({"dataset": ds.to_dict(), "message": "Dataset updated."}), 200


@evidence_bp.route("/<int:dataset_id>", methods=["DELETE"])
def delete_evidence(dataset_id: int):
    ds = db.session.get(EnvironmentalDataset, dataset_id)
    if not ds:
        return jsonify({"error": f"Dataset {dataset_id} not found."}), 404

    db.session.delete(ds)
    db.session.commit()
    return jsonify({"message": "Dataset deleted."}), 200


@evidence_bp.route("/import", methods=["POST"])
def import_evidence_csv():
    """Import environmental datasets from uploaded CSV file or csv_text JSON body."""
    csv_text = None
    if "file" in request.files:
        uploaded = request.files["file"]
        csv_text = uploaded.read().decode("utf-8-sig", errors="replace")
    else:
        payload = request.get_json(silent=True) or {}
        csv_text = payload.get("csv_text")

    if not csv_text or not csv_text.strip():
        return jsonify({"error": "No CSV file or 'csv_text' provided."}), 400

    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    required_cols = {
        "product_name",
        "impact_category",
        "low_value",
        "typical_value",
        "high_value",
        "unit",
        "source_name",
    }
    if not reader.fieldnames or not required_cols.issubset({f.strip() for f in reader.fieldnames}):
        return jsonify(
            {
                "error": f"CSV must include columns: {sorted(required_cols)}",
            }
        ), 400

    products_by_name = {p.name.lower(): p for p in Product.query.all()}
    imported = []
    errors = []

    for idx, row in enumerate(reader, start=2):
        pname = (row.get("product_name") or "").strip().lower()
        prod = products_by_name.get(pname)
        if not prod:
            errors.append(f"Row {idx}: Unknown product_name '{row.get('product_name')}'.")
            continue
        try:
            low_v = float(row["low_value"])
            typ_v = float(row["typical_value"])
            high_v = float(row["high_value"])
        except (TypeError, ValueError):
            errors.append(f"Row {idx}: Numeric impact values required.")
            continue

        year_raw = (row.get("publication_year") or "").strip()
        pub_year = int(year_raw) if year_raw.isdigit() else None
        is_illus = str(row.get("is_illustrative", "true")).strip().lower() in {"true", "1", "yes"}

        ds = EnvironmentalDataset(
            product_id=prod.id,
            impact_category=(row.get("impact_category") or "").strip().lower(),
            low_value=low_v,
            typical_value=typ_v,
            high_value=high_v,
            unit=(row.get("unit") or "").strip(),
            source_name=(row.get("source_name") or "").strip(),
            source_url=(row.get("source_url") or "").strip() or None,
            publication_year=pub_year,
            page_number=(row.get("page_number") or "").strip() or None,
            geographic_context=(row.get("geographic_context") or "").strip() or None,
            assumptions=(row.get("assumptions") or "").strip() or None,
            data_quality=(
                (row.get("data_quality") or "").strip()
                or (
                    "Illustrative sample data – not a verified published LCA value."
                    if is_illus
                    else "User-imported dataset"
                )
            ),
            is_illustrative=is_illus,
        )
        db.session.add(ds)
        imported.append(ds)

    if not imported and errors:
        return jsonify({"error": "CSV import failed.", "details": errors}), 400

    db.session.commit()
    return jsonify(
        {
            "imported_count": len(imported),
            "errors": errors,
            "datasets": [d.to_dict() for d in imported],
        }
    ), 201
