"""Interactive command-line interface for the Forza tuner."""

import os
import sys
from typing import Dict, Optional

from .constants import CAR_PRESETS
from .tuner import ForzaTune
from .utils import input_float, input_int


def _choose_preset() -> Optional[Dict[str, object]]:
    print("\nAvailable car presets:")
    keys = list(CAR_PRESETS.keys())
    for i, key in enumerate(keys, 1):
        p = CAR_PRESETS[key]
        print(f"  {i}. {p['name']} — {p['weight']}kg, {p['weight_dist']}% front, {p['hp']}hp")
    print("  0. Custom (enter your own values)")

    choice = input_int(
        f"Select a preset [0-{len(keys)}]: ", default=0, min_val=0, max_val=len(keys)
    )
    if choice == 0:
        return None
    return CAR_PRESETS[keys[choice - 1]]


def main() -> None:
    print("=" * 50)
    print("       Forza Tuning Calculator")
    print("=" * 50)

    # --- Preset or custom --------------------------------------------------
    preset = _choose_preset()
    default_stiffness = "Moderate"
    default_vehicle_type = "Performance Car"
    if preset:
        weight = preset["weight"]
        weight_dist = preset["weight_dist"]
        hp = preset["hp"]
        default_stiffness = preset.get("recommended_stiffness", default_stiffness)
        default_vehicle_type = preset.get("vehicle_type", default_vehicle_type)
        print(f"\nLoaded preset: {preset['name']}")
    else:
        print("\nEnter custom car values:")
        weight = input_float("  Weight (kg) [1271]: ", default=1271.0)
        weight_dist = input_float("  Front weight distribution % [55]: ", default=55.0)
        hp = input_float("  Horsepower [300]: ", default=300.0)

    print("\n  Vehicle types: 1=Race Car, 2=Performance Car, 3=Truck/SUV")
    vt_default = {"Race Car": 1, "Performance Car": 2, "Truck/SUV": 3}[default_vehicle_type]
    vt_choice = input_int(f"  Vehicle type [{vt_default}]: ", default=vt_default, min_val=1, max_val=3)
    vehicle_type = {1: "Race Car", 2: "Performance Car", 3: "Truck/SUV"}[vt_choice]

    print("  Spring stiffness: 1=Very Soft, 2=Soft, 3=Moderate, 4=Stiff, 5=Very Stiff")
    stiffness_keys = ["Very Soft", "Soft", "Moderate", "Stiff", "Very Stiff"]
    stiff_default = stiffness_keys.index(default_stiffness) + 1 if default_stiffness in stiffness_keys else 3
    stiff_choice = input_int(
        f"  Spring stiffness [{stiff_default}]: ", default=stiff_default, min_val=1, max_val=5,
    )
    stiffness_level = stiffness_keys[stiff_choice - 1]

    # --- Aero inputs -------------------------------------------------------
    print("\n--- Aero Setup ---")
    min_front = input_float("  Front aero MIN [0]: ", default=0.0)
    max_front = input_float("  Front aero MAX [150]: ", default=150.0)
    min_rear = input_float("  Rear aero MIN [0]: ", default=0.0)
    max_rear = input_float("  Rear aero MAX [200]: ", default=200.0)
    desired_front_pct = input_float("  Desired front aero % [50]: ", default=50.0)
    desired_rear_pct = input_float("  Desired rear aero % [50]: ", default=50.0)

    # --- Driver feedback ---------------------------------------------------
    print("\n--- Driver Feedback (1 = mild, 3 = severe) ---")
    entry_understeer = input_int("  Entry understeer [1]: ", default=1)
    exit_oversteer = input_int("  Exit oversteer [1]: ", default=1)
    mid_grip_loss = input_int("  Mid-corner grip loss [1]: ", default=1)
    bump_harshness = input_int("  Bump harshness [1]: ", default=1)
    high_speed_stability = input_int("  High speed instability [1]: ", default=1)

    # --- Phase 2 advanced settings ----------------------------------------
    print("\n--- Advanced Settings (Optional) ---")
    brake_bias = input_float("  Brake bias (% front) [52]: ", default=52.0)
    front_toe = input_float("  Front toe (deg) [-0.2]: ", default=-0.2)
    handling_pref = input_int(
        "  Handling preference [-3 oversteer .. +3 understeer] [0]: ",
        default=0, min_val=-3, max_val=3,
    )

    # --- Phase 3 expert settings ------------------------------------------
    print("\n--- Expert Tuning (Optional) ---")
    bump_stiffness = input_float("  Bump stiffness (1-12) [5]: ", default=5.0)
    rebound_stiffness = input_float("  Rebound stiffness (1-12) [8]: ", default=8.0)
    track_type = input_int(
        "  Track type [1=Tarmac, 2=Rally, 3=Off-road] [1]: ",
        default=1, min_val=1, max_val=3,
    )
    rake_offset = input_float("  Rake offset (mm, +rear higher) [0]: ", default=0.0)
    rear_camber = input_float("  Rear camber (deg) [-1.2]: ", default=-1.2)
    caster = input_float("  Caster (deg) [6]: ", default=6.0)

    # --- Build tuner -------------------------------------------------------
    tuner = ForzaTune(
        weight=weight, weight_dist=weight_dist, hp=hp,
        stiffness_level=stiffness_level, vehicle_type=vehicle_type,
    )
    tuner.calculate_aero(
        min_front, max_front, min_rear, max_rear,
        desired_front_pct, desired_rear_pct,
    )
    tuner.set_phase2_settings(brake_bias, front_toe)
    tuner.set_phase3_settings(
        bump_stiffness,
        rebound_stiffness,
        track_type,
        rake_offset,
        handling_pref,
        rear_camber,
        caster,
    )
    tuner.adjust_from_feedback(
        entry_understeer, exit_oversteer, mid_grip_loss,
        bump_harshness, high_speed_stability,
    )

    # --- Display results ---------------------------------------------------
    tuner.display_table()

    warnings = tuner.validate()
    if warnings:
        print("\n⚠️  VALIDATION WARNINGS:")
        for w in warnings:
            print(f"   {w}")
    else:
        print("\n✅ All values within recommended ranges.")

    # --- Save --------------------------------------------------------------
    save = input("\nSave to CSV? [y/N]: ").strip().lower()
    if save in ("y", "yes"):
        fname = tuner.export_to_csv()
        full_path = os.path.abspath(fname)
        print(f"\n💾 Saved to: {full_path}")
    else:
        print("\nDiscarded. Happy racing!")


def run() -> None:
    """Entry point that handles Ctrl-C gracefully."""
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAborted.")
        sys.exit(0)
