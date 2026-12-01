"""Unit tests for the deterministic EcoLoop LCA calculation engine."""

import pytest

from database.models import Product
from services.break_even import compute_metric_break_even
from services.calculation_engine import run_lca_comparison
from services.validation import ValidationError


def test_lca_calculation_shopping_bags(app):
    with app.app_context():
        su = Product.query.filter_by(category="shopping_bags", product_type="single_use").first().to_dict()
        re = Product.query.filter_by(category="shopping_bags", product_type="reusable").first().to_dict()

    res = run_lca_comparison(su, re, {"expected_uses": 100, "washing_method": "none"})
    assert res["functional_unit"] == "100 equivalent product uses"
    assert res["metrics"]["carbon"]["reusable"]["washing"] == 0.0
    assert res["metrics"]["carbon"]["single_use"]["total"] > 0
    assert res["metrics"]["carbon"]["reusable"]["per_use"] == pytest.approx(
        res["metrics"]["carbon"]["reusable"]["total"] / 100.0, abs=1e-4
    )


def test_washing_impact_changes_results_and_break_even(app):
    with app.app_context():
        su = Product.query.filter_by(category="drinking_bottles", product_type="single_use").first().to_dict()
        re = Product.query.filter_by(category="drinking_bottles", product_type="reusable").first().to_dict()

    no_wash = run_lca_comparison(su, re, {"expected_uses": 100, "washing_method": "none"})
    heavy_wash = run_lca_comparison(
        su,
        re,
        {
            "expected_uses": 100,
            "washing_method": "machine",
            "washing_frequency": 1.0,
            "water_per_wash": 2.5,
            "energy_per_wash": 0.45,
        },
    )

    assert heavy_wash["metrics"]["water"]["reusable"]["total"] > no_wash["metrics"]["water"]["reusable"]["total"]
    assert heavy_wash["metrics"]["carbon"]["reusable"]["washing"] > 0
    assert heavy_wash["break_even"]["carbon"]["break_even_uses"] > no_wash["break_even"]["carbon"]["break_even_uses"]


def test_disposal_method_and_litter_leakage_change(app):
    with app.app_context():
        su = Product.query.filter_by(category="drinking_bottles", product_type="single_use").first().to_dict()
        re = Product.query.filter_by(category="drinking_bottles", product_type="reusable").first().to_dict()

    recycling = run_lca_comparison(
        su, re, {"expected_uses": 100, "disposal_method": "recycling", "litter_leakage_pct": 0}
    )
    landfill = run_lca_comparison(
        su, re, {"expected_uses": 100, "disposal_method": "landfill", "litter_leakage_pct": 25}
    )

    assert landfill["metrics"]["carbon"]["single_use"]["end_of_life"] > recycling["metrics"]["carbon"]["single_use"]["end_of_life"]


def test_zero_denominator_and_impossible_break_even():
    # Case 1: exact zero denominator (single_use_per_use == reusable_variable_per_use)
    zero_den = compute_metric_break_even(
        metric_name="Water",
        unit="Litres",
        single_use_per_use=3.0,
        reusable_upfront_plus_eol=50.0,
        reusable_variable_per_use=3.0,
        expected_uses=100,
        reusable_lifetime=200,
    )
    assert zero_den["break_even_uses"] is None
    assert zero_den["status"] == "never_breaks_even"

    # Case 2: negative denominator (washing > single-use per use)
    neg_den = compute_metric_break_even(
        metric_name="Water",
        unit="Litres",
        single_use_per_use=2.0,
        reusable_upfront_plus_eol=50.0,
        reusable_variable_per_use=4.0,
        expected_uses=100,
        reusable_lifetime=200,
    )
    assert neg_den["break_even_uses"] is None
    assert neg_den["achievable_within_lifetime"] is False


def test_invalid_input_raises_validation_error(app):
    with app.app_context():
        su = Product.query.filter_by(category="shopping_bags", product_type="single_use").first().to_dict()
        re = Product.query.filter_by(category="shopping_bags", product_type="reusable").first().to_dict()

    with pytest.raises(ValidationError):
        run_lca_comparison(su, re, {"expected_uses": 0})

    with pytest.raises(ValidationError):
        run_lca_comparison(su, re, {"expected_uses": 50, "litter_leakage_pct": 120})

    with pytest.raises(ValidationError):
        run_lca_comparison(su, re, {"expected_uses": 50, "water_per_wash": -3})
