"""Static presets and validation ranges for the Forza tuner."""

from typing import Dict, Tuple


# ---------------------------------------------------------------------------
# Car presets (category-based; midpoint weight/dist with representative HP)
# ---------------------------------------------------------------------------
CAR_PRESETS: Dict[str, Dict[str, object]] = {
    "lightweight_rwd": {"name": "Lightweight RWD (Miata, BRZ)", "weight": 1000, "weight_dist": 51, "hp": 200, "recommended_stiffness": "Moderate", "vehicle_type": "Performance Car"},
    "performance_rwd": {"name": "Performance RWD (M2, Mustang)", "weight": 1400, "weight_dist": 53, "hp": 400, "recommended_stiffness": "Moderate", "vehicle_type": "Performance Car"},
    "supercar_rwd": {"name": "Supercar RWD (Mid-engine)", "weight": 1450, "weight_dist": 43, "hp": 600, "recommended_stiffness": "Stiff", "vehicle_type": "Performance Car"},
    "hot_hatch_fwd": {"name": "Hot Hatch FWD (Type R, GTI)", "weight": 1200, "weight_dist": 62, "hp": 260, "recommended_stiffness": "Moderate", "vehicle_type": "Performance Car"},
    "awd_performance": {"name": "AWD Performance (WRX, RS3)", "weight": 1450, "weight_dist": 57, "hp": 350, "recommended_stiffness": "Moderate", "vehicle_type": "Performance Car"},
    "awd_rally": {"name": "AWD Rally (Focus RS, GR Yaris)", "weight": 1300, "weight_dist": 56, "hp": 280, "recommended_stiffness": "Soft", "vehicle_type": "Performance Car"},
    "offroad_truck": {"name": "Off-road / Truck (Raptor, Jeep)", "weight": 2150, "weight_dist": 52, "hp": 400, "recommended_stiffness": "Soft", "vehicle_type": "Truck/SUV"},
    "track_race": {"name": "Track / Race Car (GT3, Prototype)", "weight": 1050, "weight_dist": 47, "hp": 500, "recommended_stiffness": "Very Stiff", "vehicle_type": "Race Car"},
}


# ---------------------------------------------------------------------------
# Spring stiffness presets: K-value used in the calculation
# front_kgf_mm = weight_kg * weight_dist_frac * K * 0.394
# ---------------------------------------------------------------------------
STIFFNESS_PRESETS: Dict[str, float] = {
    "Very Soft": 0.10,   # Off-road, rock crawling
    "Soft": 0.15,        # Rally, mixed surfaces
    "Moderate": 0.25,    # Street, daily driving
    "Stiff": 0.35,       # Track, smooth tarmac
    "Very Stiff": 0.50,  # Heavy aero, race cars
}

VEHICLE_TYPES: Tuple[str, ...] = ("Race Car", "Performance Car", "Truck/SUV")


# ---------------------------------------------------------------------------
# Tuning ranges
# ---------------------------------------------------------------------------
VALIDATION_RANGES: Dict[str, Tuple[float, float]] = {
    "front_arb": (1.0, 25.0),
    "rear_arb": (1.0, 25.0),
    "center_balance": (40.0, 85.0),
    "front_camber": (-3.0, 0.0),
    "rear_toe": (-0.5, 0.5),
    "front_toe": (-0.5, 0.5),
    "brake_bias": (45.0, 65.0),
    "front_accel": (0.0, 100.0),
    "front_decel": (0.0, 100.0),
    "rear_accel": (0.0, 100.0),
    "rear_decel": (0.0, 30.0),
    "bump_front": (1.0, 12.0),
    "bump_rear": (1.0, 12.0),
    "rebound_front": (1.0, 12.0),
    "rebound_rear": (1.0, 12.0),
    "ride_height_front": (70.0, 180.0),
    "ride_height_rear": (70.0, 180.0),
    "rear_camber": (-3.0, 0.0),
    "caster": (4.0, 8.0),
    "front_tire_psi": (22.0, 35.0),
    "rear_tire_psi": (22.0, 35.0),
    "final_drive": (2.5, 5.0),
    "front_aero": (0.0, 300.0),
    "rear_aero": (0.0, 300.0),
}
