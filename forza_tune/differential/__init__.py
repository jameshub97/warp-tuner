"""Vehicle-type-specific differential profiles, calculator, and warnings."""

from .calculator import compute_diff, list_profiles, PROFILE_CLAMPS
from .profiles import DIFF_PROFILES, get_profile, is_auto, profile_surface
from .warnings import validate_diff

__all__ = [
    "DIFF_PROFILES",
    "compute_diff",
    "list_profiles",
    "validate_diff",
    "get_profile",
    "is_auto",
    "profile_surface",
    "PROFILE_CLAMPS",
]
