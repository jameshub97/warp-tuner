"""Input validation for the Warp Tuner API.

Every field is checked before it reaches the tuning maths, so bad input gets a
clear 400 ("weight must be between 100 and 5000") instead of a server error or
a nonsense tune (a negative spring rate, NaN in the response).

Ranges match the sliders and selects in the pages. Free-number fields (weight,
power, aero limits) get generous but physical bounds.
"""

import math
from typing import Any, Dict, List, Optional


class ValidationError(Exception):
    """A single bad field, reported back to the caller as a 400."""

    def __init__(self, field: str, message: str):
        super().__init__(f"{field} {message}")
        self.field = field
        self.message = f"{field} {message}"


def _number(data: Dict[str, Any], field: str, default: float, lo: float, hi: float, integer: bool = False):
    if field not in data:
        return default
    value = data[field]
    # bool is a subclass of int in Python; "true" isn't a weight.
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValidationError(field, "must be a number")
    try:
        number = float(value)
    except ValueError:
        raise ValidationError(field, "must be a number") from None
    if not math.isfinite(number):
        raise ValidationError(field, "must be a finite number")
    if integer and not number.is_integer():
        raise ValidationError(field, "must be a whole number")
    if not lo <= number <= hi:
        raise ValidationError(field, f"must be between {_fmt(lo)} and {_fmt(hi)}")
    return int(number) if integer else number


def _text(data: Dict[str, Any], field: str, default: str, max_len: int = 60) -> str:
    if field not in data:
        return default
    value = data[field]
    if not isinstance(value, str):
        raise ValidationError(field, "must be text")
    if len(value) > max_len:
        raise ValidationError(field, f"must be at most {max_len} characters")
    return value


def _flag(data: Dict[str, Any], field: str) -> bool:
    value = data.get(field, False)
    if not isinstance(value, bool):
        raise ValidationError(field, "must be true or false")
    return value


def _text_list(data: Dict[str, Any], field: str, max_items: int = 50) -> List[str]:
    value = data.get(field, [])
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(field, "must be a list")
    if len(value) > max_items:
        raise ValidationError(field, f"must have at most {max_items} items")
    if not all(isinstance(item, str) and len(item) <= 60 for item in value):
        raise ValidationError(field, "must be a list of names")
    return value


def _fmt(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else str(n)


def require_object(data: Optional[Any]) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise ValidationError("body", "must be a JSON object")
    return data


def parse_tune(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the payload for /api/calculate and /api/export."""
    data = require_object(data)
    p = {
        # Car
        "weight": _number(data, "weight", 1271, 100, 5000),
        "weight_dist": _number(data, "weight_dist", 55, 30, 70),
        "hp": _number(data, "hp", 300, 1, 5000),
        "stiffness_level": _text(data, "stiffness_level", "Moderate"),
        "vehicle_type": _text(data, "vehicle_type", "Performance Car"),
        # Aero
        "min_front": _number(data, "min_front", 0, 0, 1000),
        "max_front": _number(data, "max_front", 150, 0, 1000),
        "min_rear": _number(data, "min_rear", 0, 0, 1000),
        "max_rear": _number(data, "max_rear", 200, 0, 1000),
        "desired_front_pct": _number(data, "desired_front_pct", 50, 0, 100),
        "desired_rear_pct": _number(data, "desired_rear_pct", 50, 0, 100),
        # Feedback sliders
        "entry_understeer": _number(data, "entry_understeer", 1, 1, 3, integer=True),
        "exit_oversteer": _number(data, "exit_oversteer", 1, 1, 3, integer=True),
        "mid_grip_loss": _number(data, "mid_grip_loss", 1, 1, 3, integer=True),
        "bump_harshness": _number(data, "bump_harshness", 1, 1, 3, integer=True),
        "high_speed_stability": _number(data, "high_speed_stability", 1, 1, 3, integer=True),
        # Advanced
        "brake_bias": _number(data, "brake_bias", 52, 45, 65),
        "front_toe": _number(data, "front_toe", -0.2, -0.5, 0.5),
        "handling_pref": _number(data, "handling_pref", 0, -3, 3, integer=True),
        # Expert
        "bump_stiffness": _number(data, "bump_stiffness", 5, 1, 12),
        "rebound_stiffness": _number(data, "rebound_stiffness", 8, 1, 12),
        "track_type": _number(data, "track_type", 1, 1, 3, integer=True),
        "rake_offset": _number(data, "rake_offset", 0, -10, 10),
        "rear_camber": _number(data, "rear_camber", -1.2, -3, 0),
        "caster": _number(data, "caster", 6, 4, 8),
        "front_tire_psi": _number(data, "front_tire_psi", 28, 22, 35),
        "rear_tire_psi": _number(data, "rear_tire_psi", 26, 22, 35),
        "final_drive": _number(data, "final_drive", 3.5, 2.5, 5.0),
        # Differential
        "diff_profile": _text(data, "diff_profile", "auto"),
        "entry_rotation": _number(data, "entry_rotation", 2, 1, 3, integer=True),
        "exit_oversteer_slider": _number(data, "exit_oversteer_slider", 2, 1, 3, integer=True),
        "awd_bias": _number(data, "awd_bias", 2, 1, 3, integer=True),
        # Which sections the user opened
        "expert_used": _flag(data, "expert_used"),
        "phase4_used": _flag(data, "phase4_used"),
    }
    if p["min_front"] > p["max_front"]:
        raise ValidationError("min_front", "must not be more than max_front")
    if p["min_rear"] > p["max_rear"]:
        raise ValidationError("min_rear", "must not be more than max_rear")
    return p


def parse_engine(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the payload for /api/engine/calculate."""
    data = require_object(data)
    return {
        "current_hp": _number(data, "current_hp", 300, 50, 1500),
        "current_torque": _number(data, "current_torque", 350, 100, 2000),
        "displacement": _number(data, "displacement", 2.0, 0.5, 8.0),
        "weight_kg": _number(data, "weight_kg", 1271, 500, 3500),
        "current_pi": _number(data, "current_pi", 500, 100, 999, integer=True),
        "engine_swap": _text(data, "engine_swap", "stock"),
        "aspiration": _text(data, "aspiration", "Naturally Aspirated"),
        "bolt_ons": _text_list(data, "bolt_ons"),
    }
