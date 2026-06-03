"""Static lookup table of differential archetypes.

Each profile lists the *baseline* diff values for a given vehicle/surface
combination. Use ``"auto"`` to fall back to the formula in :class:`ForzaTune`.
"""

from typing import Dict, Optional


DIFF_PROFILES: Dict[str, Dict[str, object]] = {
    "auto": {
        "name": "Auto (formula-based)",
        "base": None,
        "notes": "Computed from weight distribution, track type, and handling preference.",
        "surface": None,
    },
    "tarmac_race": {
        "name": "Tarmac · Race Car",
        "base": {"front_accel": 35, "front_decel": 0, "rear_accel": 75, "rear_decel": 15, "center_balance": 60},
        "notes": "Stable under braking, power oversteer on exit.",
        "surface": "tarmac",
    },
    "tarmac_performance": {
        "name": "Tarmac · Performance Car",
        "base": {"front_accel": 30, "front_decel": 0, "rear_accel": 65, "rear_decel": 10, "center_balance": 55},
        "notes": "Balanced entry/exit, predictable.",
        "surface": "tarmac",
    },
    "rally_mixed": {
        "name": "Rally · Mixed Surface",
        "base": {"front_accel": 25, "front_decel": 0, "rear_accel": 60, "rear_decel": 5, "center_balance": 65},
        "notes": "Loose entry rotation, controlled exit.",
        "surface": "rally",
    },
    "offroad_truck": {
        "name": "Off-Road · Truck",
        "base": {"front_accel": 20, "front_decel": 0, "rear_accel": 55, "rear_decel": 0, "center_balance": 70},
        "notes": "Maximum rotation, stability reduced.",
        "surface": "offroad",
    },
    "drift": {
        "name": "Drift · Play",
        "base": {"front_accel": 15, "front_decel": 0, "rear_accel": 85, "rear_decel": 0, "center_balance": 80},
        "notes": "Extreme oversteer, requires countersteer.",
        "surface": "tarmac",
    },
}


def get_profile(key: str) -> Dict[str, object]:
    """Return a profile dict, falling back to ``tarmac_performance``."""
    return DIFF_PROFILES.get(key, DIFF_PROFILES["tarmac_performance"])


def is_auto(key: str) -> bool:
    """True when the caller should defer to the formula path."""
    profile = DIFF_PROFILES.get(key)
    return profile is None or profile.get("base") is None


def profile_surface(key: str) -> Optional[str]:
    profile = DIFF_PROFILES.get(key)
    return None if profile is None else profile.get("surface")  # type: ignore[return-value]
