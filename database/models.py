"""SQLAlchemy ORM models for EcoLoop."""

from datetime import datetime, timezone
from database.db import db


def utcnow():
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class Product(db.Model):
    """Product model representing a single-use or reusable item."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False, unique=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    material = db.Column(db.String(120), nullable=False)
    product_type = db.Column(db.String(40), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    manufacturing_data = db.Column(db.JSON, nullable=False, default=dict)
    transportation_data = db.Column(db.JSON, nullable=False, default=dict)
    disposal_data = db.Column(db.JSON, nullable=False, default=dict)
    default_assumptions = db.Column(db.JSON, nullable=False, default=dict)
    purchase_cost = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    datasets = db.relationship(
        "EnvironmentalDataset",
        backref="product",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "material": self.material,
            "product_type": self.product_type,
            "description": self.description,
            "manufacturing_data": self.manufacturing_data or {},
            "transportation_data": self.transportation_data or {},
            "disposal_data": self.disposal_data or {},
            "default_assumptions": self.default_assumptions or {},
            "purchase_cost": round(float(self.purchase_cost or 0.0), 2),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class EnvironmentalDataset(db.Model):
    """Environmental LCA evidence dataset associated with a product."""

    __tablename__ = "environmental_datasets"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False, index=True
    )
    impact_category = db.Column(db.String(60), nullable=False, index=True)
    low_value = db.Column(db.Float, nullable=False)
    typical_value = db.Column(db.Float, nullable=False)
    high_value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(80), nullable=False)
    source_name = db.Column(db.String(255), nullable=False)
    source_url = db.Column(db.String(500), nullable=True)
    publication_year = db.Column(db.Integer, nullable=True)
    page_number = db.Column(db.String(40), nullable=True)
    geographic_context = db.Column(db.String(160), nullable=True)
    assumptions = db.Column(db.Text, nullable=True)
    data_quality = db.Column(db.String(255), nullable=False)
    is_illustrative = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product.name if self.product else None,
            "category": self.product.category if self.product else None,
            "material": self.product.material if self.product else None,
            "impact_category": self.impact_category,
            "low_value": self.low_value,
            "typical_value": self.typical_value,
            "high_value": self.high_value,
            "unit": self.unit,
            "source_name": self.source_name,
            "source_url": self.source_url,
            "publication_year": self.publication_year,
            "page_number": self.page_number,
            "geographic_context": self.geographic_context,
            "assumptions": self.assumptions,
            "data_quality": self.data_quality,
            "is_illustrative": bool(self.is_illustrative),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Scenario(db.Model):
    """Saved comparative scenario stored in SQLite."""

    __tablename__ = "scenarios"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, nullable=False, default="")
    category = db.Column(db.String(80), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True)
    assumptions_json = db.Column(db.JSON, nullable=False, default=dict)
    results_json = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    product = db.relationship("Product", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "product_id": self.product_id,
            "assumptions": self.assumptions_json or {},
            "results": self.results_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Analysis(db.Model):
    """Persisted calculation history for dashboard recent analyses."""

    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)
    product_category = db.Column(db.String(80), nullable=False, index=True)
    single_use_product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False
    )
    reusable_product_id = db.Column(
        db.Integer, db.ForeignKey("products.id"), nullable=False
    )
    assumptions_json = db.Column(db.JSON, nullable=False, default=dict)
    results_json = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    single_use_product = db.relationship(
        "Product", foreign_keys=[single_use_product_id], lazy=True
    )
    reusable_product = db.relationship(
        "Product", foreign_keys=[reusable_product_id], lazy=True
    )

    def to_dict(self):
        return {
            "id": self.id,
            "product_category": self.product_category,
            "single_use_product_id": self.single_use_product_id,
            "reusable_product_id": self.reusable_product_id,
            "single_use_name": (
                self.single_use_product.name if self.single_use_product else None
            ),
            "reusable_name": (
                self.reusable_product.name if self.reusable_product else None
            ),
            "assumptions": self.assumptions_json or {},
            "results": self.results_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Reference(db.Model):
    """Academic and methodological reference records."""

    __tablename__ = "references"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    authors = db.Column(db.String(255), nullable=False)
    publication_year = db.Column(db.Integer, nullable=False)
    publisher = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    citation = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "authors": self.authors,
            "publication_year": self.publication_year,
            "publisher": self.publisher,
            "url": self.url,
            "citation": self.citation,
            "notes": self.notes,
        }
