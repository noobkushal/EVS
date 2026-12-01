"""Deterministic Life-Cycle Assessment (LCA) calculation engine for EcoLoop."""

import math
from typing import Any, Dict

from services.break_even import compute_metric_break_even
from services.recommendation import generate_recommendation
from services.validation import validate_assumptions

# Documented transparent use-phase conversion factors (deterministic constants)
# Grid electricity emission factor adapted for India (~0.71 kg CO2e / kWh = 0.1972 kg CO2e / MJ)
GRID_CARBON_KG_PER_MJ = 0.197
WATER_SUPPLY_CARBON_KG_PER_LITRE = 0.0005
DETERGENT_CARBON_PER_WASH = {
    "none": 0.0,
    "hand": 0.005,
    "machine": 0.015,
}
DETERGENT_ENERGY_PER_WASH = {
    "none": 0.0,
    "hand": 0.01,
    "machine": 0.04,
}
DETERGENT_WATER_PER_WASH = {
    "none": 0.0,
    "hand": 0.0,
    "machine": 0.0,
}


def _extract_tier_values(stage_dict: Dict[str, Any], tier: str) -> Dict[str, float]:
    """Retrieve carbon, energy, water values for the chosen scenario tier."""
    if tier in ("low", "typical", "high") and isinstance(stage_dict.get(tier), dict):
        src = stage_dict[tier]
    else:
        src = stage_dict
    return {
        "carbon": float(src.get("carbon", stage_dict.get("carbon", 0.0))),
        "energy": float(src.get("energy", stage_dict.get("energy", 0.0))),
        "water": float(src.get("water", stage_dict.get("water", 0.0))),
    }


def _compute_eol_values(
    disposal_data: Dict[str, Any], disposal_method: str, litter_leakage_pct: float
) -> Dict[str, float]:
    """Compute end-of-life impact combining formal disposal pathway and litter leakage."""
    pathway = disposal_data.get(disposal_method) or disposal_data.get("landfill") or {}
    litter = disposal_data.get("litter_penalty") or {}
    litter_frac = litter_leakage_pct / 100.0
    managed_frac = 1.0 - litter_frac

    return {
        metric: (
            managed_frac * float(pathway.get(metric, 0.0))
            + litter_frac * float(litter.get(metric, 0.0))
        )
        for metric in ("carbon", "energy", "water")
    }


def _compute_washing_per_use(assumptions: Dict[str, Any]) -> Dict[str, float]:
    """Compute per-use washing carbon (kg CO2e), energy (MJ), and water (L)."""
    if not assumptions["washing_enabled"] or assumptions["washing_frequency"] <= 0:
        return {"carbon": 0.0, "energy": 0.0, "water": 0.0}

    freq = assumptions["washing_frequency"]
    method = assumptions["washing_method"]
    water_wash = assumptions["water_per_wash"]
    energy_wash = assumptions["energy_per_wash"]

    carbon_per_wash = (
        energy_wash * GRID_CARBON_KG_PER_MJ
        + water_wash * WATER_SUPPLY_CARBON_KG_PER_LITRE
        + DETERGENT_CARBON_PER_WASH.get(method, 0.0)
    )
    energy_per_wash_total = energy_wash + DETERGENT_ENERGY_PER_WASH.get(method, 0.0)
    water_per_wash_total = water_wash + DETERGENT_WATER_PER_WASH.get(method, 0.0)

    return {
        "carbon": freq * carbon_per_wash,
        "energy": freq * energy_per_wash_total,
        "water": freq * water_per_wash_total,
    }


def run_lca_comparison(
    single_use_product: Dict[str, Any],
    reusable_product: Dict[str, Any],
    raw_assumptions: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    Execute a deterministic cradle-to-grave comparison between one single-use
    product and one reusable product over the same functional unit (N uses).
    """
    assumptions = validate_assumptions(
        raw_assumptions,
        single_use_defaults=single_use_product.get("default_assumptions"),
        reusable_defaults=reusable_product.get("default_assumptions"),
        single_use_cost_default=float(single_use_product.get("purchase_cost", 2.0)),
        reusable_cost_default=float(reusable_product.get("purchase_cost", 120.0)),
    )

    n_uses = assumptions["expected_uses"]
    lifetime = assumptions["reusable_lifetime"]
    tier = assumptions["scenario_tier"]
    mfg_mult = assumptions["manufacturing_multiplier"]
    trans_mult = assumptions["transportation_multiplier"]
    disposal_method = assumptions["disposal_method"]
    litter_pct = assumptions["litter_leakage_pct"]

    su_mfg = _extract_tier_values(single_use_product["manufacturing_data"], tier)
    su_trans = _extract_tier_values(single_use_product["transportation_data"], tier)
    su_eol = _compute_eol_values(
        single_use_product["disposal_data"], disposal_method, litter_pct
    )

    re_mfg = _extract_tier_values(reusable_product["manufacturing_data"], tier)
    re_trans = _extract_tier_values(reusable_product["transportation_data"], tier)
    re_eol = _compute_eol_values(
        reusable_product["disposal_data"], disposal_method, litter_pct
    )

    # Apply scenario multipliers (default 1.0) to reusable upfront/transport if user edits them
    for metric in ("carbon", "energy", "water"):
        re_mfg[metric] *= mfg_mult
        re_trans[metric] *= trans_mult
        su_trans[metric] *= trans_mult

    wash_per_use = _compute_washing_per_use(assumptions)
    reusable_units = math.ceil(n_uses / max(1, lifetime))

    metric_meta = {
        "carbon": {"label": "Carbon Emissions", "unit": "kg CO2e"},
        "energy": {"label": "Energy Consumption", "unit": "MJ"},
        "water": {"label": "Water Consumption", "unit": "Litres"},
    }

    metrics_out: Dict[str, Dict[str, Any]] = {}
    break_even_out: Dict[str, Dict[str, Any]] = {}

    for metric, meta in metric_meta.items():
        su_per_item = su_mfg[metric] + su_trans[metric] + su_eol[metric]
        su_total_mfg = n_uses * su_mfg[metric]
        su_total_trans = n_uses * su_trans[metric]
        su_total_eol = n_uses * su_eol[metric]
        su_total = n_uses * su_per_item

        re_upfront_one = re_mfg[metric] + re_trans[metric] + re_eol[metric]
        re_total_mfg = reusable_units * re_mfg[metric]
        re_total_trans = reusable_units * re_trans[metric]
        re_total_eol = reusable_units * re_eol[metric]
        re_total_wash = n_uses * wash_per_use[metric]
        re_total = re_total_mfg + re_total_trans + re_total_eol + re_total_wash
        re_per_use = re_total / n_uses

        savings = su_total - re_total
        savings_pct = (savings / su_total * 100.0) if su_total > 0 else 0.0

        metrics_out[metric] = {
            "label": meta["label"],
            "unit": meta["unit"],
            "single_use": {
                "manufacturing": round(su_total_mfg, 4),
                "transportation": round(su_total_trans, 4),
                "usage": 0.0,
                "washing": 0.0,
                "end_of_life": round(su_total_eol, 4),
                "total": round(su_total, 4),
                "per_use": round(su_per_item, 5),
            },
            "reusable": {
                "manufacturing": round(re_total_mfg, 4),
                "transportation": round(re_total_trans, 4),
                "usage": 0.0,
                "washing": round(re_total_wash, 4),
                "end_of_life": round(re_total_eol, 4),
                "upfront_plus_eol_per_unit": round(re_upfront_one, 4),
                "washing_per_use": round(wash_per_use[metric], 5),
                "total": round(re_total, 4),
                "per_use": round(re_per_use, 5),
            },
            "savings": round(savings, 4),
            "savings_percentage": round(savings_pct, 2),
        }

        break_even_out[metric] = compute_metric_break_even(
            metric_name=meta["label"],
            unit=meta["unit"],
            single_use_per_use=su_per_item,
            reusable_upfront_plus_eol=re_upfront_one,
            reusable_variable_per_use=wash_per_use[metric],
            expected_uses=n_uses,
            reusable_lifetime=lifetime,
        )

    # Economic Cost Analysis (strictly separated from environmental metrics)
    su_cost_per_use = assumptions["single_use_cost"]
    su_total_cost = n_uses * su_cost_per_use
    wash_cost_per_use = (
        assumptions["washing_frequency"] * assumptions["cost_per_wash"]
        if assumptions["washing_enabled"]
        else 0.0
    )
    re_purchase_total = reusable_units * assumptions["reusable_cost"]
    re_wash_cost_total = n_uses * wash_cost_per_use
    re_total_cost = re_purchase_total + re_wash_cost_total
    cost_savings = su_total_cost - re_total_cost
    cost_savings_pct = (
        (cost_savings / su_total_cost * 100.0) if su_total_cost > 0 else 0.0
    )

    economic_break_even = compute_metric_break_even(
        metric_name="Cost (INR)",
        unit="₹",
        single_use_per_use=su_cost_per_use,
        reusable_upfront_plus_eol=assumptions["reusable_cost"],
        reusable_variable_per_use=wash_cost_per_use,
        expected_uses=n_uses,
        reusable_lifetime=lifetime,
    )

    cost_out = {
        "currency": "INR",
        "symbol": "₹",
        "single_use_total": round(su_total_cost, 2),
        "single_use_per_use": round(su_cost_per_use, 2),
        "reusable_purchase_total": round(re_purchase_total, 2),
        "reusable_washing_total": round(re_wash_cost_total, 2),
        "reusable_total": round(re_total_cost, 2),
        "reusable_per_use": round(re_total_cost / n_uses, 2),
        "cost_savings": round(cost_savings, 2),
        "cost_savings_percentage": round(cost_savings_pct, 2),
        "economic_break_even_uses": economic_break_even["break_even_uses"],
        "economic_break_even": economic_break_even,
    }

    recommendation = generate_recommendation(
        single_use_name=single_use_product["name"],
        reusable_name=reusable_product["name"],
        assumptions=assumptions,
        metrics=metrics_out,
        break_even=break_even_out,
    )

    return {
        "functional_unit": f"{n_uses} equivalent product uses",
        "single_use_items_avoided": n_uses if reusable_units >= 1 else 0,
        "reusable_units_required": reusable_units,
        "single_use_product": {
            "id": single_use_product["id"],
            "name": single_use_product["name"],
            "category": single_use_product["category"],
            "material": single_use_product["material"],
        },
        "reusable_product": {
            "id": reusable_product["id"],
            "name": reusable_product["name"],
            "category": reusable_product["category"],
            "material": reusable_product["material"],
        },
        "assumptions": assumptions,
        "metrics": metrics_out,
        "break_even": break_even_out,
        "cost": cost_out,
        "recommendation": recommendation,
        "transparency_notes": {
            "grid_carbon_factor_kg_per_mj": GRID_CARBON_KG_PER_MJ,
            "water_supply_carbon_kg_per_l": WATER_SUPPLY_CARBON_KG_PER_LITRE,
            "detergent_carbon_per_wash_kg": DETERGENT_CARBON_PER_WASH.get(
                assumptions["washing_method"], 0.0
            ),
            "data_disclaimer": (
                "Baseline product inventories use illustrative sample LCA values aligned "
                "with ISO 14040/14044 boundaries; verify specific local data in Evidence Library."
            ),
        },
    }
