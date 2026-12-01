"""Product CRUD REST API endpoints for EcoLoop."""

from flask import Blueprint, jsonify, request

from database.db import db
from database.models import Product
from services.validation import validate_product_payload

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


@products_bp.route("", methods=["GET"])
def list_products():
    category = request.args.get("category")
    product_type = request.args.get("product_type")

    query = Product.query
    if category:
        query = query.filter_by(category=category.strip())
    if product_type:
        query = query.filter_by(product_type=product_type.strip())

    products = [p.to_dict() for p in query.order_by(Product.id.asc()).all()]
    return jsonify({"products": products, "count": len(products)}), 200


@products_bp.route("/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": f"Product {product_id} not found."}), 404
    return jsonify({"product": product.to_dict()}), 200


@products_bp.route("", methods=["POST"])
def create_product():
    data = request.get_json(silent=True)
    ok, err = validate_product_payload(data, partial=False)
    if not ok:
        return jsonify({"error": err}), 400

    if Product.query.filter_by(name=data["name"].strip()).first():
        return jsonify({"error": "A product with this name already exists."}), 409

    product = Product(
        name=data["name"].strip(),
        category=data["category"].strip(),
        material=data["material"].strip(),
        product_type=data["product_type"].strip(),
        description=str(data.get("description", "")).strip(),
        manufacturing_data=data.get("manufacturing_data") or {"carbon": 0.0, "energy": 0.0, "water": 0.0},
        transportation_data=data.get("transportation_data") or {"carbon": 0.0, "energy": 0.0, "water": 0.0},
        disposal_data=data.get("disposal_data") or {
            "landfill": {"carbon": 0.0, "energy": 0.0, "water": 0.0},
            "recycling": {"carbon": 0.0, "energy": 0.0, "water": 0.0},
            "incineration": {"carbon": 0.0, "energy": 0.0, "water": 0.0},
            "litter_penalty": {"carbon": 0.0, "energy": 0.0, "water": 0.0},
        },
        default_assumptions=data.get("default_assumptions") or {},
        purchase_cost=float(data.get("purchase_cost", 0.0)),
    )
    db.session.add(product)
    db.session.commit()
    return jsonify({"product": product.to_dict(), "message": "Product created."}), 201


@products_bp.route("/<int:product_id>", methods=["PUT"])
def update_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": f"Product {product_id} not found."}), 404

    data = request.get_json(silent=True)
    ok, err = validate_product_payload(data, partial=True)
    if not ok:
        return jsonify({"error": err}), 400

    for field in ("name", "category", "material", "product_type", "description"):
        if field in data and data[field] is not None:
            setattr(product, field, str(data[field]).strip())

    for json_field in ("manufacturing_data", "transportation_data", "disposal_data", "default_assumptions"):
        if json_field in data and isinstance(data[json_field], dict):
            setattr(product, json_field, data[json_field])

    if "purchase_cost" in data:
        product.purchase_cost = float(data["purchase_cost"])

    db.session.commit()
    return jsonify({"product": product.to_dict(), "message": "Product updated."}), 200


@products_bp.route("/<int:product_id>", methods=["DELETE"])
def delete_product(product_id: int):
    product = db.session.get(Product, product_id)
    if not product:
        return jsonify({"error": f"Product {product_id} not found."}), 404

    db.session.delete(product)
    db.session.commit()
    return jsonify({"message": "Product deleted."}), 200
