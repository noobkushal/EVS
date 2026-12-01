"""Scenario comparison engine ensuring identical functional units and boundaries."""

from typing import Any, Dict, List

from services.calculation_engine import run_lca_comparison


def compare_scenarios(
    single_use_product: Dict[str, Any],
    reusable_product: Dict[str, Any],
    scenarios: List[Dict[str, Any]],
    standardized_uses: int | None = None,
) -> Dict[str, Any]:
    """
    Evaluate multiple scenarios side-by-side.
    If standardized_uses is given, all scenarios are evaluated on the exact same
    functional unit (standardized_uses) for strict comparability.
    """
    compared = []
    for item in scenarios:
        assumptions = dict(item.get("assumptions", {}))
        if standardized_uses is not None:
            assumptions["expected_uses"] = standardized_uses

        calc = run_lca_comparison(single_use_product, reusable_product, assumptions)
        compared.append(
            {
                "id": item.get("id"),
                "name": item.get("name", "Scenario"),
                "description": item.get("description", ""),
                "category": single_use_product["category"],
                "assumptions": calc["assumptions"],
                "carbon_reusable": calc["metrics"]["carbon"]["reusable"]["total"],
                "carbon_single_use": calc["metrics"]["carbon"]["single_use"]["total"],
                "energy_reusable": calc["metrics"]["energy"]["reusable"]["total"],
                "energy_single_use": calc["metrics"]["energy"]["single_use"]["total"],
                "water_reusable": calc["metrics"]["water"]["reusable"]["total"],
                "water_single_use": calc["metrics"]["water"]["single_use"]["total"],
                "carbon_break_even": calc["break_even"]["carbon"]["break_even_uses"],
                "energy_break_even": calc["break_even"]["energy"]["break_even_uses"],
                "water_break_even": calc["break_even"]["water"]["break_even_uses"],
                "cost_reusable": calc["cost"]["reusable_total"],
                "cost_single_use": calc["cost"]["single_use_total"],
                "cost_savings": calc["cost"]["cost_savings"],
                "recommendation": calc["recommendation"]["headline"],
                "full_results": calc,
            }
        )

    return {
        "functional_unit": (
            f"{standardized_uses} equivalent product uses (standardized)"
            if standardized_uses
            else "Per-scenario modeled uses"
        ),
        "category": single_use_product["category"],
        "scenarios": compared,
    }
