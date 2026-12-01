"""Deterministic break-even calculation utilities for EcoLoop."""

import math
from typing import Any, Dict, List


def compute_metric_break_even(
    metric_name: str,
    unit: str,
    single_use_per_use: float,
    reusable_upfront_plus_eol: float,
    reusable_variable_per_use: float,
    expected_uses: int,
    reusable_lifetime: int,
    max_curve_uses: int | None = None,
) -> Dict[str, Any]:
    """
    Calculate the reuse break-even point for a single indicator independently.

    Linear formula when single_use_per_use > reusable_variable_per_use:
        Break-even uses = ceil(reusable_upfront / (single_use_per_use - reusable_variable_per_use))

    If reusable_lifetime < break_even_uses, we also evaluate multi-unit cumulative
    replacements to verify whether break-even is achievable within one item's lifetime.
    """
    net_savings_per_use = single_use_per_use - reusable_variable_per_use

    if reusable_upfront_plus_eol <= 0 and net_savings_per_use >= 0:
        break_even_uses = 1
        status = "already_better"
        achievable_within_lifetime = True
        explanation = (
            f"Under current assumptions, the reusable option already has lower {metric_name} "
            f"impact from use 1 ({unit})."
        )
    elif net_savings_per_use <= 0:
        break_even_uses = None
        status = "never_breaks_even"
        achievable_within_lifetime = False
        explanation = (
            f"Break-even is not achieved for {metric_name}: each reuse cycle's washing/variable "
            f"impact ({reusable_variable_per_use:.4f} {unit}/use) equals or exceeds the single-use "
            f"per-use impact ({single_use_per_use:.4f} {unit}/use)."
        )
    else:
        raw_break_even = math.ceil(reusable_upfront_plus_eol / net_savings_per_use)
        break_even_uses = max(1, int(raw_break_even))
        achievable_within_lifetime = break_even_uses <= reusable_lifetime

        if expected_uses >= break_even_uses and achievable_within_lifetime:
            status = "achievable"
            explanation = (
                f"Reusable becomes preferable for {metric_name} after {break_even_uses} uses, "
                f"which is met by your modeled {expected_uses} uses (lifetime: {reusable_lifetime})."
            )
        elif achievable_within_lifetime:
            status = "more_reuse_needed"
            explanation = (
                f"Reusable requires {break_even_uses} uses to break even on {metric_name}, "
                f"which is within its {reusable_lifetime}-use lifetime but above your {expected_uses} uses."
            )
        else:
            status = "beyond_lifetime"
            explanation = (
                f"Calculated linear break-even ({break_even_uses} uses) exceeds the expected "
                f"reusable lifetime ({reusable_lifetime} uses) for {metric_name}."
            )

    upper_x = max_curve_uses or max(
        expected_uses,
        reusable_lifetime,
        (break_even_uses + 20) if break_even_uses else 100,
    )
    upper_x = min(max(upper_x, 20), 1000)

    series = build_cumulative_series(
        single_use_per_use=single_use_per_use,
        reusable_upfront_plus_eol=reusable_upfront_plus_eol,
        reusable_variable_per_use=reusable_variable_per_use,
        reusable_lifetime=reusable_lifetime,
        max_uses=upper_x,
        break_even_uses=break_even_uses,
    )

    return {
        "metric": metric_name,
        "unit": unit,
        "break_even_uses": break_even_uses,
        "achievable_within_lifetime": achievable_within_lifetime,
        "status": status,
        "net_savings_per_use": round(net_savings_per_use, 5),
        "explanation": explanation,
        "series": series,
    }


def build_cumulative_series(
    single_use_per_use: float,
    reusable_upfront_plus_eol: float,
    reusable_variable_per_use: float,
    reusable_lifetime: int,
    max_uses: int,
    break_even_uses: int | None = None,
) -> List[Dict[str, float]]:
    """Build sampled cumulative impact points from 0 to max_uses for plotting."""
    step = max(1, max_uses // 25)
    points_x = set(range(0, max_uses + 1, step))
    points_x.add(1)
    points_x.add(max_uses)
    if break_even_uses and 1 <= break_even_uses <= max_uses:
        points_x.add(break_even_uses)

    series = []
    for n in sorted(points_x):
        su_cum = n * single_use_per_use
        if n == 0:
            re_cum = reusable_upfront_plus_eol
        else:
            units_needed = math.ceil(n / max(1, reusable_lifetime))
            re_cum = (units_needed * reusable_upfront_plus_eol) + (
                n * reusable_variable_per_use
            )
        series.append(
            {
                "uses": n,
                "single_use": round(su_cum, 4),
                "reusable": round(re_cum, 4),
            }
        )
    return series
