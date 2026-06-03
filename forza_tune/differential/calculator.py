"""Apply weight-distribution and driver-feedback adjustments to a base diff profile."""

from typing import Dict, Optional

from ..utils import clamp
from .profiles import DIFF_PROFILES, get_profile, is_auto


# Per-field clamps used when a profile is active. These are wider than the
# default formula clamps so that off-road / drift archetypes can express
# their full range; ``warnings.validate_diff`` flags surfaces-specific risks.
PROFILE_CLAMPS = {
    "front_accel": (0, 100),
    "front_decel": (0, 100),
    "rear_accel": (0, 100),
    "rear_decel": (0, 30),
    "center_balance": (40, 85),
}


def compute_diff(
    profile_key: str,
    weight_dist: float,
    entry_rotation: int = 2,
    exit_oversteer: int = 2,
    awd_bias: int = 2,
) -> Optional[Dict[str, object]]:
    """Return adjusted diff settings for a profile, or ``None`` for ``"auto"``.

    Parameters
    ----------
    profile_key
        A key into ``DIFF_PROFILES``. ``"auto"`` returns ``None`` so the caller
        can fall back to the original formula.
    weight_dist
        Front weight distribution % (50 = neutral).
    entry_rotation, exit_oversteer, awd_bias
        Driver-feedback sliders on a 1..3 scale (2 = neutral).
    """
    if is_auto(profile_key):
        return None

    profile = get_profile(profile_key)
    base = dict(profile["base"])  # type: ignore[arg-type]

    front_accel = float(base["front_accel"])
    front_decel = float(base["front_decel"])
    rear_accel = float(base["rear_accel"])
    rear_decel = float(base["rear_decel"])
    center = float(base["center_balance"])

    # Weight distribution correction: more front weight => more rear bias.
    if weight_dist > 55:
        center += 5
        rear_decel += 5
    elif weight_dist < 50:
        center -= 5
        rear_decel -= 5

    # Entry rotation slider (1=stable, 2=balanced, 3=loose).
    er = int(clamp(int(entry_rotation), 1, 3))
    if er == 3:
        front_decel = max(0.0, front_decel - 5)
        rear_decel = max(0.0, rear_decel - 10)
    elif er == 1:
        rear_decel += 10

    # Exit oversteer slider (1=grip, 2=balanced, 3=loose).
    eo = int(clamp(int(exit_oversteer), 1, 3))
    if eo == 3:
        rear_accel += 10
    elif eo == 1:
        rear_accel -= 10

    # AWD bias slider (1=front bias, 2=balanced, 3=rear bias).
    ab = int(clamp(int(awd_bias), 1, 3))
    if ab == 3:
        center += 10
    elif ab == 1:
        center -= 10

    fa_lo, fa_hi = PROFILE_CLAMPS["front_accel"]
    fd_lo, fd_hi = PROFILE_CLAMPS["front_decel"]
    ra_lo, ra_hi = PROFILE_CLAMPS["rear_accel"]
    rd_lo, rd_hi = PROFILE_CLAMPS["rear_decel"]
    cb_lo, cb_hi = PROFILE_CLAMPS["center_balance"]

    return {
        "front_accel": round(clamp(front_accel, fa_lo, fa_hi), 1),
        "front_decel": round(clamp(front_decel, fd_lo, fd_hi), 1),
        "rear_accel": round(clamp(rear_accel, ra_lo, ra_hi), 1),
        "rear_decel": round(clamp(rear_decel, rd_lo, rd_hi), 1),
        "center_balance": round(clamp(center, cb_lo, cb_hi), 1),
        "notes": str(profile["notes"]),
        "profile_key": profile_key,
        "profile_name": str(profile["name"]),
    }


def list_profiles() -> Dict[str, Dict[str, object]]:
    """Public-facing list (key + name + notes) for UI population."""
    return {
        key: {
            "name": prof["name"],
            "notes": prof["notes"],
            "surface": prof.get("surface"),
        }
        for key, prof in DIFF_PROFILES.items()
    }
