"""Input validation and normalization for EcoLoop LCA calculations."""

from typing import Any, Dict, Tuple


VALID_WASHING_METHODS = {"hand", "machine", "none"}
VALID_DISPOSAL_METHODS = {"landfill", "recycling", "incineration", "composting"}
VALID_SCENARIO_TIERS = {"low", "typical", "high", "custom"}


class ValidationError(ValueError):
    """Raised when user inputs fail LCA validation rules."""

    def __init__(self, message: str, field: str | None = None):
        super().__init__(message)
        self.message = message
        self.field = field


def _to_float(value: Any, field: str, default: float) -> float:
    if value is None or value == "":
        return float(default)
    try:
        num = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"'{field}' must be a valid number.", field) from exc
    if num != num:  # NaN check
        raise ValidationError(f"'{field}' cannot be NaN.", field)
    return num


def _to_int(value: Any, field: str, default: int) -> int:
    if value is None or value == "":
        return int(default)
    try:
        num_f = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"'{field}' must be a valid integer.", field) from exc
    if num_f != num_f or not num_f.is_integer():
        raise ValidationError(f"'{field}' must be a whole number.", field)
    return int(num_f)


def validate_assumptions(
    raw: Dict[str, Any] | None,
    single_use_defaults: Dict[str, Any] | None = None,
    reusable_defaults: Dict[str, Any] | None = None,
    single_use_cost_default: float = 2.0,
    reusable_cost_default: float = 120.0,
) -> Dict[str, Any]:
    """Validate and normalize calculation assumptions."""
    raw = raw or {}
    su_def = single_use_defaults or {}
    re_def = reusable_defaults or {}

    expected_uses = _to_int(
        raw.get("expected_uses"),
        "expected_uses",
        re_def.get("expected_uses", 100),
    )
    if expected_uses < 1 or expected_uses > 10000:
        raise ValidationError(
            "'expected_uses' must be between 1 and 10,000.", "expected_uses"
        )

    reusable_lifetime = _to_int(
        raw.get("reusable_lifetime"),
        "reusable_lifetime",
        re_def.get("reusable_lifetime", max(150, expected_uses)),
    )
    if reusable_lifetime < 1 or reusable_lifetime > 50000:
        raise ValidationError(
            "'reusable_lifetime' must be between 1 and 50,000.", "reusable_lifetime"
        )

    washing_method = str(
        raw.get("washing_method", re_def.get("washing_method", "hand"))
    ).lower().strip()
    if washing_method not in VALID_WASHING_METHODS:
        raise ValidationError(
            f"'washing_method' must be one of {sorted(VALID_WASHING_METHODS)}.",
            "washing_method",
        )

    washing_frequency = _to_float(
        raw.get("washing_frequency"),
        "washing_frequency",
        re_def.get("washing_frequency", 0.5),
    )
    if washing_frequency < 0 or washing_frequency > 10:
        raise ValidationError(
            "'washing_frequency' must be between 0 and 10 washes per use.",
            "washing_frequency",
        )

    water_per_wash = _to_float(
        raw.get("water_per_wash"),
        "water_per_wash",
        re_def.get("water_per_wash", 1.0),
    )
    if water_per_wash < 0 or water_per_wash > 500:
        raise ValidationError(
            "'water_per_wash' must be between 0 and 500 Litres.", "water_per_wash"
        )

    energy_per_wash = _to_float(
        raw.get("energy_per_wash"),
        "energy_per_wash",
        re_def.get("energy_per_wash", 0.1),
    )
    if energy_per_wash < 0 or energy_per_wash > 100:
        raise ValidationError(
            "'energy_per_wash' must be between 0 and 100 MJ.", "energy_per_wash"
        )

    cost_per_wash = _to_float(
        raw.get("cost_per_wash"),
        "cost_per_wash",
        re_def.get("cost_per_wash", 0.5),
    )
    if cost_per_wash < 0 or cost_per_wash > 500:
        raise ValidationError(
            "'cost_per_wash' must be between 0 and 500 INR.", "cost_per_wash"
        )

    washing_enabled = raw.get("washing_enabled")
    if washing_enabled is False or washing_method == "none":
        washing_method = "none"
        washing_frequency = 0.0
        water_per_wash = 0.0
        energy_per_wash = 0.0
        cost_per_wash = 0.0

    disposal_method = str(
        raw.get("disposal_method", re_def.get("disposal_method", su_def.get("disposal_method", "landfill")))
    ).lower().strip()
    if disposal_method not in VALID_DISPOSAL_METHODS:
        raise ValidationError(
            f"'disposal_method' must be one of {sorted(VALID_DISPOSAL_METHODS)}.",
            "disposal_method",
        )

    litter_leakage_pct = _to_float(
        raw.get("litter_leakage_pct"),
        "litter_leakage_pct",
        su_def.get("litter_leakage_pct", 5.0),
    )
    if litter_leakage_pct < 0 or litter_leakage_pct > 100:
        raise ValidationError(
            "'litter_leakage_pct' must be between 0 and 100%.", "litter_leakage_pct"
        )

    single_use_cost = _to_float(
        raw.get("single_use_cost"), "single_use_cost", single_use_cost_default
    )
    if single_use_cost < 0:
        raise ValidationError(
            "'single_use_cost' cannot be negative.", "single_use_cost"
        )

    reusable_cost = _to_float(
        raw.get("reusable_cost"), "reusable_cost", reusable_cost_default
    )
    if reusable_cost < 0:
        raise ValidationError("'reusable_cost' cannot be negative.", "reusable_cost")

    scenario_tier = str(raw.get("scenario_tier", "typical")).lower().strip()
    if scenario_tier not in VALID_SCENARIO_TIERS:
        raise ValidationError(
            f"'scenario_tier' must be one of {sorted(VALID_SCENARIO_TIERS)}.",
            "scenario_tier",
        )

    manufacturing_multiplier = _to_float(
        raw.get("manufacturing_multiplier"), "manufacturing_multiplier", 1.0
    )
    if manufacturing_multiplier <= 0 or manufacturing_multiplier > 20:
        raise ValidationError(
            "'manufacturing_multiplier' must be > 0 and <= 20.",
            "manufacturing_multiplier",
        )

    transportation_multiplier = _to_float(
        raw.get("transportation_multiplier"), "transportation_multiplier", 1.0
    )
    if transportation_multiplier < 0 or transportation_multiplier > 20:
        raise ValidationError(
            "'transportation_multiplier' must be between 0 and 20.",
            "transportation_multiplier",
        )

    return {
        "expected_uses": expected_uses,
        "reusable_lifetime": reusable_lifetime,
        "washing_enabled": washing_method != "none" and washing_frequency > 0,
        "washing_method": washing_method,
        "washing_frequency": round(washing_frequency, 4),
        "water_per_wash": round(water_per_wash, 4),
        "energy_per_wash": round(energy_per_wash, 4),
        "cost_per_wash": round(cost_per_wash, 4),
        "disposal_method": disposal_method,
        "litter_leakage_pct": round(litter_leakage_pct, 2),
        "single_use_cost": round(single_use_cost, 2),
        "reusable_cost": round(reusable_cost, 2),
        "scenario_tier": scenario_tier,
        "manufacturing_multiplier": round(manufacturing_multiplier, 4),
        "transportation_multiplier": round(transportation_multiplier, 4),
    }


def validate_product_payload(data: Dict[str, Any], partial: bool = False) -> Tuple[bool, str | None]:
    """Validate product create/update JSON payload."""
    if not isinstance(data, dict):
        return False, "Request body must be a JSON object."

    if not partial:
        required = ["name", "category", "material", "product_type"]
        for field in required:
            if not data.get(field):
                return False, f"Missing required field '{field}'."

    if "product_type" in data and data["product_type"] not in {"single_use", "reusable"}:
        return False, "'product_type' must be 'single_use' or 'reusable'."

    if "purchase_cost" in data:
        try:
            cost = float(data["purchase_cost"])
            if cost < 0:
                return False, "'purchase_cost' cannot be negative."
        except (TypeError, ValueError):
            return False, "'purchase_cost' must be numeric."

    return True, None
