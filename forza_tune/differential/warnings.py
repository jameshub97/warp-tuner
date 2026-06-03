"""Surface-aware diff sanity checks."""

from typing import List

from .profiles import profile_surface


def validate_diff(
    profile_key: str,
    front_decel: float,
    rear_decel: float,
    center_balance: float,
    rear_accel: float,
) -> List[str]:
    """Return a list of human-readable warnings for the given diff state."""
    warnings: List[str] = []
    surface = profile_surface(profile_key) or "tarmac"

    if surface in ("offroad", "rally"):
        if front_decel > 5:
            warnings.append("Front decel >5% reduces entry rotation on loose surfaces.")
        if rear_decel > 15:
            warnings.append("Rear decel >15% may cause understeer on loose surfaces.")
        if center_balance < 60:
            warnings.append("Center balance <60% rear may cause front-end washout on dirt.")
    else:  # tarmac / drift
        if rear_decel < 5:
            warnings.append("Rear decel <5% raises lift-off oversteer risk on tarmac.")
        if center_balance > 75 and surface != "tarmac":
            # Drift profiles legitimately push center high — only warn off-tarmac.
            warnings.append("Center balance >75% rear may cause oversteer at high speed.")
        if rear_accel > 90 and surface == "tarmac":
            warnings.append("Rear accel >90% will spin tires under hard exit on tarmac.")

    return warnings
