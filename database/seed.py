"""Database seeding utilities for EcoLoop."""

import json
from pathlib import Path
from database.db import db
from database.models import (
    Analysis,
    EnvironmentalDataset,
    Product,
    Reference,
    Scenario,
)


def _load_json(path: Path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def seed_database(data_dir=None):
    """Populate initial products, datasets, references, scenarios, and sample analysis if empty."""
    base_data = (
        Path(data_dir)
        if data_dir
        else Path(__file__).resolve().parent.parent / "data"
    )

    if Reference.query.count() == 0:
        refs = _load_json(base_data / "references.json")
        for ref_item in refs:
            db.session.add(Reference(**ref_item))
        db.session.flush()

    if Product.query.count() == 0:
        products = _load_json(base_data / "products.json")
        for prod_item in products:
            db.session.add(Product(**prod_item))
        db.session.flush()

    product_by_name = {p.name: p for p in Product.query.all()}

    if EnvironmentalDataset.query.count() == 0:
        datasets = _load_json(base_data / "lca_datasets.json")
        for item in datasets:
            prod = product_by_name.get(item["product_name"])
            if not prod:
                continue
            db.session.add(
                EnvironmentalDataset(
                    product_id=prod.id,
                    impact_category=item["impact_category"],
                    low_value=item["low_value"],
                    typical_value=item["typical_value"],
                    high_value=item["high_value"],
                    unit=item["unit"],
                    source_name=item["source_name"],
                    source_url=item.get("source_url"),
                    publication_year=item.get("publication_year"),
                    page_number=item.get("page_number"),
                    geographic_context=item.get("geographic_context"),
                    assumptions=item.get("assumptions"),
                    data_quality=item["data_quality"],
                    is_illustrative=item.get("is_illustrative", True),
                )
            )
        db.session.flush()

    if Scenario.query.count() == 0:
        _seed_default_scenarios(product_by_name)

    if Analysis.query.count() == 0:
        _seed_default_analyses(product_by_name)

    db.session.commit()


def _seed_default_scenarios(product_by_name):
    """Create deterministic Low, Typical, and High impact default scenarios."""
    from services.calculation_engine import run_lca_comparison

    bag_su = product_by_name.get("Single-Use HDPE Plastic Bag")
    bag_re = product_by_name.get("Reusable Cotton Bag")
    bot_su = product_by_name.get("Single-Use PET Plastic Bottle")
    bot_re = product_by_name.get("Reusable Stainless Steel Bottle")

    presets = []
    if bag_su and bag_re:
        presets.extend(
            [
                {
                    "name": "Low-Impact Bag Scenario",
                    "description": "Optimistic cotton production, minimal cold washing, and recycling end-of-life.",
                    "category": "shopping_bags",
                    "product_id": bag_re.id,
                    "single_use": bag_su,
                    "reusable": bag_re,
                    "assumptions": {
                        "expected_uses": 120,
                        "reusable_lifetime": 180,
                        "scenario_tier": "low",
                        "washing_frequency": 0.1,
                        "washing_method": "hand",
                        "water_per_wash": 0.8,
                        "energy_per_wash": 0.03,
                        "cost_per_wash": 0.5,
                        "disposal_method": "recycling",
                        "litter_leakage_pct": 1.0,
                        "single_use_cost": 2.0,
                        "reusable_cost": 110.0,
                    },
                },
                {
                    "name": "Typical Bag Scenario",
                    "description": "Balanced everyday shopping bag assumptions with occasional machine washing.",
                    "category": "shopping_bags",
                    "product_id": bag_re.id,
                    "single_use": bag_su,
                    "reusable": bag_re,
                    "assumptions": {
                        "expected_uses": 100,
                        "reusable_lifetime": 150,
                        "scenario_tier": "typical",
                        "washing_frequency": 0.2,
                        "washing_method": "machine",
                        "water_per_wash": 1.5,
                        "energy_per_wash": 0.18,
                        "cost_per_wash": 1.2,
                        "disposal_method": "landfill",
                        "litter_leakage_pct": 5.0,
                        "single_use_cost": 2.0,
                        "reusable_cost": 120.0,
                    },
                },
                {
                    "name": "High-Impact Bag Scenario",
                    "description": "Heavy cotton impact, frequent warm machine washes, and short effective reuse life.",
                    "category": "shopping_bags",
                    "product_id": bag_re.id,
                    "single_use": bag_su,
                    "reusable": bag_re,
                    "assumptions": {
                        "expected_uses": 50,
                        "reusable_lifetime": 80,
                        "scenario_tier": "high",
                        "washing_frequency": 0.5,
                        "washing_method": "machine",
                        "water_per_wash": 3.0,
                        "energy_per_wash": 0.35,
                        "cost_per_wash": 2.0,
                        "disposal_method": "incineration",
                        "litter_leakage_pct": 8.0,
                        "single_use_cost": 2.0,
                        "reusable_cost": 150.0,
                    },
                },
            ]
        )

    if bot_su and bot_re:
        presets.extend(
            [
                {
                    "name": "Low-Impact Bottle Scenario",
                    "description": "Cold hand rinse every 3 uses with recycled steel end-of-life.",
                    "category": "drinking_bottles",
                    "product_id": bot_re.id,
                    "single_use": bot_su,
                    "reusable": bot_re,
                    "assumptions": {
                        "expected_uses": 220,
                        "reusable_lifetime": 600,
                        "scenario_tier": "low",
                        "washing_frequency": 0.33,
                        "washing_method": "hand",
                        "water_per_wash": 0.5,
                        "energy_per_wash": 0.02,
                        "cost_per_wash": 0.25,
                        "disposal_method": "recycling",
                        "litter_leakage_pct": 2.0,
                        "single_use_cost": 20.0,
                        "reusable_cost": 400.0,
                    },
                },
                {
                    "name": "Typical Bottle Scenario",
                    "description": "Daily refilled stainless steel bottle with quick hand rinse every two uses.",
                    "category": "drinking_bottles",
                    "product_id": bot_re.id,
                    "single_use": bot_su,
                    "reusable": bot_re,
                    "assumptions": {
                        "expected_uses": 180,
                        "reusable_lifetime": 500,
                        "scenario_tier": "typical",
                        "washing_frequency": 0.5,
                        "washing_method": "hand",
                        "water_per_wash": 0.75,
                        "energy_per_wash": 0.05,
                        "cost_per_wash": 0.4,
                        "disposal_method": "recycling",
                        "litter_leakage_pct": 5.0,
                        "single_use_cost": 20.0,
                        "reusable_cost": 450.0,
                    },
                },
                {
                    "name": "High-Impact Bottle Scenario",
                    "description": "Hot machine dishwasher cycle after every single refill.",
                    "category": "drinking_bottles",
                    "product_id": bot_re.id,
                    "single_use": bot_su,
                    "reusable": bot_re,
                    "assumptions": {
                        "expected_uses": 120,
                        "reusable_lifetime": 300,
                        "scenario_tier": "high",
                        "washing_frequency": 1.0,
                        "washing_method": "machine",
                        "water_per_wash": 2.2,
                        "energy_per_wash": 0.35,
                        "cost_per_wash": 1.5,
                        "disposal_method": "landfill",
                        "litter_leakage_pct": 10.0,
                        "single_use_cost": 20.0,
                        "reusable_cost": 550.0,
                    },
                },
            ]
        )

    for item in presets:
        result = run_lca_comparison(
            item["single_use"].to_dict(),
            item["reusable"].to_dict(),
            item["assumptions"],
        )
        db.session.add(
            Scenario(
                name=item["name"],
                description=item["description"],
                category=item["category"],
                product_id=item["product_id"],
                assumptions_json=item["assumptions"],
                results_json=result,
            )
        )


def _seed_default_analyses(product_by_name):
    """Seed two initial analyses so Dashboard has rich live database data immediately."""
    from services.calculation_engine import run_lca_comparison

    pairs = [
        (
            "shopping_bags",
            product_by_name.get("Single-Use HDPE Plastic Bag"),
            product_by_name.get("Reusable Cotton Bag"),
            {
                "expected_uses": 100,
                "reusable_lifetime": 150,
                "scenario_tier": "typical",
                "washing_frequency": 0.2,
                "washing_method": "machine",
                "water_per_wash": 1.5,
                "energy_per_wash": 0.18,
                "cost_per_wash": 1.2,
                "disposal_method": "landfill",
                "litter_leakage_pct": 5.0,
                "single_use_cost": 2.0,
                "reusable_cost": 120.0,
            },
        ),
        (
            "drinking_bottles",
            product_by_name.get("Single-Use PET Plastic Bottle"),
            product_by_name.get("Reusable Stainless Steel Bottle"),
            {
                "expected_uses": 180,
                "reusable_lifetime": 500,
                "scenario_tier": "typical",
                "washing_frequency": 0.5,
                "washing_method": "hand",
                "water_per_wash": 0.75,
                "energy_per_wash": 0.05,
                "cost_per_wash": 0.4,
                "disposal_method": "recycling",
                "litter_leakage_pct": 5.0,
                "single_use_cost": 20.0,
                "reusable_cost": 450.0,
            },
        ),
    ]

    for category, su, reu, assumptions in pairs:
        if su and reu:
            results = run_lca_comparison(su.to_dict(), reu.to_dict(), assumptions)
            db.session.add(
                Analysis(
                    product_category=category,
                    single_use_product_id=su.id,
                    reusable_product_id=reu.id,
                    assumptions_json=assumptions,
                    results_json=results,
                )
            )
