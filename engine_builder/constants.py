"""Static data for engine swaps, bolt-ons, and aspiration types."""

from typing import Dict, List


# Each swap has a base HP/torque and default aspiration. ``hp = None`` means
# "keep the user's current engine" (Stock).
ENGINE_SWAPS: Dict[str, Dict[str, object]] = {
    "stock":           {"name": "Stock",                            "hp": None, "torque": None, "displacement": None, "aspiration": None},
    "turbo_i4_2_0":    {"name": "2.0L Turbo I4 (300hp)",            "hp": 300,  "torque": 400,  "displacement": 2.0,  "aspiration": "Turbo"},
    "v6_3_0":          {"name": "3.0L V6 (350hp)",                  "hp": 350,  "torque": 380,  "displacement": 3.0,  "aspiration": "Naturally Aspirated"},
    "v8_5_0":          {"name": "5.0L V8 (450hp)",                  "hp": 450,  "torque": 540,  "displacement": 5.0,  "aspiration": "Naturally Aspirated"},
    "v8_sc_6_2":       {"name": "6.2L Supercharged V8 (650hp)",     "hp": 650,  "torque": 850,  "displacement": 6.2,  "aspiration": "Supercharged"},
    "rotary_13b":      {"name": "Rotary 13B (300hp)",               "hp": 300,  "torque": 280,  "displacement": 1.3,  "aspiration": "Turbo"},
    "race_v8":         {"name": "Race V8 (800hp)",                  "hp": 800,  "torque": 850,  "displacement": 5.7,  "aspiration": "Naturally Aspirated"},
}


# ``forced_induction_only`` upgrades are unavailable on NA setups.
BOLT_ON_UPGRADES: Dict[str, Dict[str, object]] = {
    "air_filter":  {"name": "Race Air Filter",  "hp_gain": 5,  "forced_induction_only": False},
    "exhaust":     {"name": "Race Exhaust",     "hp_gain": 10, "forced_induction_only": False},
    "cams":        {"name": "Race Camshaft",    "hp_gain": 15, "forced_induction_only": False},
    "pistons":     {"name": "Race Pistons",     "hp_gain": 10, "forced_induction_only": False},
    "intercooler": {"name": "Race Intercooler", "hp_gain": 5,  "forced_induction_only": True},
    "flywheel":    {"name": "Race Flywheel",    "hp_gain": 0,  "forced_induction_only": False, "note": "Faster revs"},
}


ASPIRATION_TYPES: List[str] = [
    "Naturally Aspirated",
    "Turbo",
    "Supercharged",
    "Twin-Turbo",
]


# Torque multiplier applied on top of HP*1.1, plus a textual power-curve hint.
ASPIRATION_MODIFIERS: Dict[str, Dict[str, object]] = {
    "Naturally Aspirated": {
        "torque_mult": 1.00,
        "curve": "Linear power, high-end peak",
    },
    "Turbo": {
        "torque_mult": 1.15,
        "curve": "Peaky mid-range torque, high-end power drop-off",
    },
    "Supercharged": {
        "torque_mult": 1.25,
        "curve": "Linear torque from low RPM, predictable",
    },
    "Twin-Turbo": {
        "torque_mult": 1.20,
        "curve": "Broad torque curve, minimal lag",
    },
}


# PI bands used for the rough class estimate.
PI_CLASSES = [
    (901, 999, "X",  "X class — extreme builds"),
    (801, 900, "S2", "S2 class — high competition"),
    (701, 800, "S1", "S1 class — fast but manageable"),
    (601, 700, "A",  "A class — sweet spot"),
    (501, 600, "B",  "B class — balanced"),
    (401, 500, "C",  "C class — good for learning"),
    (301, 400, "D",  "D class — slow & friendly"),
    (100, 300, "E",  "E class — entry tier"),
]
