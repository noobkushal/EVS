"""Deterministic rule-based recommendation engine for EcoLoop."""

from typing import Any, Dict


def generate_recommendation(
    single_use_name: str,
    reusable_name: str,
    assumptions: Dict[str, Any],
    metrics: Dict[str, Dict[str, Any]],
    break_even: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Generate a transparent, deterministic recommendation purely from calculated results.

    Possible primary statuses:
    - "Reusable alternative recommended"
    - "Single-use alternative has lower modeled impact"
    - "More reuse is required"
    - "Results depend strongly on washing assumptions"
    """
    expected_uses = assumptions["expected_uses"]
    lifetime = assumptions["reusable_lifetime"]

    carbon_savings = metrics["carbon"]["savings"]
    energy_savings = metrics["energy"]["savings"]
    water_savings = metrics["water"]["savings"]

    carbon_be = break_even["carbon"]["break_even_uses"]
    energy_be = break_even["energy"]["break_even_uses"]
    water_be = break_even["water"]["break_even_uses"]

    reusable_carbon_total = metrics["carbon"]["reusable"]["total"]
    reusable_carbon_wash = metrics["carbon"]["reusable"]["washing"]
    reusable_water_total = metrics["water"]["reusable"]["total"]
    reusable_water_wash = metrics["water"]["reusable"]["washing"]

    wash_carbon_share = (
        (reusable_carbon_wash / reusable_carbon_total)
        if reusable_carbon_total > 0
        else 0.0
    )
    wash_water_share = (
        (reusable_water_wash / reusable_water_total)
        if reusable_water_total > 0
        else 0.0
    )

    washing_sensitive = (
        assumptions["washing_enabled"]
        and (wash_carbon_share >= 0.45 or wash_water_share >= 0.45)
        and (carbon_savings < 0 or water_savings < 0 or energy_savings < 0)
    )

    if washing_sensitive:
        headline = "Results depend strongly on washing assumptions"
        badge = "warning"
    elif carbon_savings > 0 and energy_savings > 0 and water_savings >= 0:
        headline = "Reusable alternative recommended"
        badge = "positive"
    elif carbon_savings > 0 and energy_savings > 0 and water_savings < 0:
        # e.g., Cotton bag saves carbon & energy after break-even, while agricultural water remains higher
        if carbon_be and expected_uses >= carbon_be:
            headline = "Reusable alternative recommended"
            badge = "positive"
        else:
            headline = "More reuse is required"
            badge = "info"
    elif (carbon_be is not None and carbon_be <= lifetime and expected_uses < carbon_be) or (
        energy_be is not None and energy_be <= lifetime and expected_uses < energy_be
    ):
        headline = "More reuse is required"
        badge = "info"
    else:
        headline = "Single-use alternative has lower modeled impact"
        badge = "warning"

    be_text = (
        f"{carbon_be} uses"
        if carbon_be is not None
        else "beyond modeled washing balance (does not break even)"
    )

    detail_parts = [
        f"Your {reusable_name} requires approximately {be_text} to offset its higher "
        f"manufacturing and end-of-life carbon footprint compared with the selected "
        f"{single_use_name}, under the current assumptions ({expected_uses} modeled uses)."
    ]

    if water_be is None:
        detail_parts.append(
            "On water consumption, washing water per use exceeds the single-use product's "
            "water footprint, so water break-even is not achieved under current washing settings."
        )
    elif water_be > expected_uses:
        detail_parts.append(
            f"Water break-even occurs around {water_be} uses (above your {expected_uses} modeled uses)."
        )
    else:
        detail_parts.append(
            f"Both carbon (break-even: {carbon_be} uses) and water (break-even: {water_be} uses) "
            f"favor reuse at {expected_uses} uses."
        )

    if washing_sensitive:
        detail_parts.append(
            "Use-phase washing accounts for a large share of total reusable impact; reducing "
            "wash frequency, temperature/energy, or rinse water substantially improves results."
        )

    return {
        "headline": headline,
        "badge": badge,
        "summary": " ".join(detail_parts),
        "washing_carbon_share_pct": round(wash_carbon_share * 100, 1),
        "washing_water_share_pct": round(wash_water_share * 100, 1),
        "carbon_break_even_uses": carbon_be,
        "energy_break_even_uses": energy_be,
        "water_break_even_uses": water_be,
    }
