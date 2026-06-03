"""Core ForzaTune model: spring, ARB, aero, ride height, diff, damper calculations."""

import csv
from typing import Dict, List, Optional, Tuple

from .constants import STIFFNESS_PRESETS, VALIDATION_RANGES, VEHICLE_TYPES
from .differential import compute_diff, validate_diff
from .utils import clamp


class ForzaTune:
    """Calculate and adjust Forza tuning parameters."""

    def __init__(
        self,
        weight: float = 1271.0,
        weight_dist: float = 55.0,
        hp: float = 300.0,
        stiffness_level: str = "Moderate",
        vehicle_type: str = "Performance Car",
    ):
        self.weight = float(weight)
        self.weight_dist = float(weight_dist)
        self.hp = float(hp)
        if stiffness_level not in STIFFNESS_PRESETS:
            stiffness_level = "Moderate"
        self.stiffness_level: str = stiffness_level
        self.stiffness_k: float = STIFFNESS_PRESETS[stiffness_level]
        if vehicle_type not in VEHICLE_TYPES:
            vehicle_type = "Performance Car"
        self.vehicle_type: str = vehicle_type

        # Base values
        self.front_spring: float = 0.0
        self.rear_spring: float = 0.0
        self.front_arb: float = 15.0
        self.rear_arb: float = 15.0
        self.center_balance: float = self.weight_dist
        self.front_camber: float = -1.5
        self.rear_toe: float = -0.15
        self.front_toe: float = -0.2
        self.brake_bias: float = 52.0
        self.front_accel: float = 30.0
        self.front_decel: float = 0.0
        self.rear_accel: float = 65.0
        self.rear_decel: float = 10.0
        self.handling_pref: int = 0
        # Differential profile system (layered on top of the formula).
        self.diff_profile: str = "auto"
        self.diff_profile_name: str = "Auto (formula-based)"
        self.diff_notes: str = ""
        self.entry_rotation: int = 2
        self.exit_oversteer: int = 2
        self.awd_bias: int = 2
        self.diff_warnings: List[str] = []
        self.bump_front: float = 6.0
        self.bump_rear: float = 5.0
        self.rebound_front: float = 9.0
        self.rebound_rear: float = 8.0
        self.ride_height_front: float = 100.0
        self.ride_height_rear: float = 105.0
        self.track_type: int = 1  # 1=Tarmac, 2=Rally, 3=Off-road
        self.rake_offset: float = 0.0
        self.rear_camber: float = -1.2
        self.caster: float = 6.0
        self.recommended_front_psi, self.recommended_rear_psi = self.recommended_tire_pressures(
            self.weight, self.vehicle_type, self.track_type,
        )
        self.front_tire_psi: float = self.recommended_front_psi
        self.rear_tire_psi: float = self.recommended_rear_psi
        self.final_drive: float = 3.5
        self.front_aero: float = 0.0
        self.rear_aero: float = 0.0

        # Calculated values
        self.calculate_springs()
        self._derive_base_arb()

    # --- Step 1: Spring calculator -----------------------------------------

    @staticmethod
    def recommended_tire_pressures(
        weight_kg: float,
        vehicle_type: str = "Performance Car",
        track_type: int = 1,
    ) -> Tuple[float, float]:
        """Return (front, rear) cold tire pressure baseline (psi).

        Trucks/SUVs use lower pressure off-road for traction and ride. Race
        and performance cars use weight-based baselines and target ~32 psi hot.
        """
        if vehicle_type == "Truck/SUV":
            if track_type == 3:        # Off-road
                return (22.0, 20.0)
            if track_type == 2:        # Rally / mixed
                return (26.0, 24.0)
            return (29.0, 29.0)        # Tarmac/Street truck

        weight_lbs = float(weight_kg) * 2.20462
        if weight_lbs < 2500:
            return (27.0, 27.0)
        if weight_lbs < 3500:
            return (28.0, 28.0)
        return (30.0, 31.0)

    def calculate_springs(self) -> Tuple[float, float]:
        """Calculate front and rear spring rates (kgf/mm) from stiffness preset."""
        k = STIFFNESS_PRESETS.get(self.stiffness_level, 0.25)
        # Calibrated factor: produces community-standard values across the K range.
        front = self.weight * (self.weight_dist / 100.0) * k * 0.394
        rear = self.weight * ((100.0 - self.weight_dist) / 100.0) * k * 0.394
        self.front_spring = round(front, 1)
        self.rear_spring = round(rear, 1)
        self.stiffness_k = k
        return self.front_spring, self.rear_spring

    # --- Step 2: Derived base values ---------------------------------------

    def _derive_base_arb(self) -> None:
        """Set base ARB values proportional to weight distribution."""
        # Heavier front = stiffer front ARB
        self.front_arb = round(10.0 + (self.weight_dist - 50.0) * 0.25, 2)
        self.rear_arb = round(10.0 + ((100.0 - self.weight_dist) - 50.0) * 0.25, 2)

    def calculate_aero(
        self,
        min_front: float,
        max_front: float,
        min_rear: float,
        max_rear: float,
        desired_front_pct: float,
        desired_rear_pct: float,
    ) -> Tuple[float, float]:
        """Calculate aero values from min/max ranges and desired %."""
        self.front_aero = round(
            min_front + (desired_front_pct / 100.0) * (max_front - min_front), 2
        )
        self.rear_aero = round(
            min_rear + (desired_rear_pct / 100.0) * (max_rear - min_rear), 2
        )
        return self.front_aero, self.rear_aero

    def calculate_ride_heights(
        self, track_type: int = 1, rake_offset: float = 0.0
    ) -> Tuple[float, float]:
        """Derive front/rear ride height (mm) from track type, weight, springs.

        track_type: 1=Tarmac, 2=Rally, 3=Off-road.
        rake_offset: extra rake in mm; positive raises rear / lowers front.
        """
        if track_type == 2:
            base = 125.0
        elif track_type == 3:
            base = 160.0
        else:
            base = 95.0

        # Heavier cars need more clearance, up to +20mm at 3000kg.
        weight_adj = max(0.0, (self.weight - 1000.0) / 2000.0 * 20.0)

        # Stiffer springs sit lower; reference 50 kgf/mm = neutral.
        front_spring_adj = (50.0 - self.front_spring) / 10.0 * 3.0
        rear_spring_adj = (50.0 - self.rear_spring) / 10.0 * 3.0

        # Base aero rake: front 5mm lower than rear.
        front = base + weight_adj + front_spring_adj - 5.0 - float(rake_offset)
        rear = base + weight_adj + rear_spring_adj + float(rake_offset)

        self.track_type = int(track_type)
        self.rake_offset = float(rake_offset)
        self.ride_height_front = round(clamp(front, 70.0, 180.0), 1)
        self.ride_height_rear = round(clamp(rear, 70.0, 180.0), 1)
        return self.ride_height_front, self.ride_height_rear

    def calculate_diff_settings(
        self,
        handling_pref: int = 0,
        track_type: int = 1,
        diff_profile: str = "auto",
        entry_rotation: int = 2,
        exit_oversteer: int = 2,
        awd_bias: int = 2,
    ) -> Dict[str, float]:
        """Auto-calculate the 5 AWD differential settings.

        When ``diff_profile`` is anything other than ``"auto"`` the profile
        baseline (with weight-distribution + 3 driver-feedback adjustments) is
        used. Otherwise the original formula is applied.

        handling_pref: -3 (car oversteers, add stability) .. +3 (car understeers, add rotation).
        track_type: 1=Tarmac, 2=Rally, 3=Off-road.
        """
        self.diff_profile = str(diff_profile)
        self.entry_rotation = int(clamp(int(entry_rotation), 1, 3))
        self.exit_oversteer = int(clamp(int(exit_oversteer), 1, 3))
        self.awd_bias = int(clamp(int(awd_bias), 1, 3))

        profile_result = compute_diff(
            self.diff_profile,
            self.weight_dist,
            self.entry_rotation,
            self.exit_oversteer,
            self.awd_bias,
        )
        if profile_result is not None:
            self.front_accel = float(profile_result["front_accel"])
            self.front_decel = float(profile_result["front_decel"])
            self.rear_accel = float(profile_result["rear_accel"])
            self.rear_decel = float(profile_result["rear_decel"])
            self.center_balance = float(profile_result["center_balance"])
            self.diff_notes = str(profile_result["notes"])
            self.diff_profile_name = str(profile_result["profile_name"])
            self.handling_pref = int(clamp(int(handling_pref), -3, 3))
            self.track_type = int(track_type)
            self.diff_warnings = validate_diff(
                self.diff_profile,
                self.front_decel,
                self.rear_decel,
                self.center_balance,
                self.rear_accel,
            )
            return {
                "front_accel": self.front_accel,
                "front_decel": self.front_decel,
                "rear_accel": self.rear_accel,
                "rear_decel": self.rear_decel,
                "center_balance": self.center_balance,
            }

        # --- Formula path (unchanged behaviour) ---
        self.diff_profile_name = "Auto (formula-based)"
        self.diff_notes = "Computed from weight distribution, track type, and handling preference."
        wd = self.weight_dist
        pref = int(clamp(int(handling_pref), -3, 3))
        tt = int(track_type)

        # Front accel: higher = understeer on power. 25-45%.
        front_accel = 30.0 + ((wd - 50.0) / 10.0) * 5.0 - (pref * 2.0)
        front_accel = clamp(front_accel, 25.0, 45.0)

        # Front decel: 0% is standard for AWD.
        front_decel = 0.0

        # Rear accel: higher = oversteer on exit. 55-85%.
        rear_accel = 65.0 + ((50.0 - wd) / 10.0) * 10.0 + (pref * 3.0)
        rear_accel = clamp(rear_accel, 55.0, 85.0)

        # Rear decel: track-dependent baseline.
        if tt == 2:
            rear_decel = 15.0  # Rally: more rotation
        elif tt == 3:
            rear_decel = 20.0  # Off-road: more stability
        else:
            rear_decel = 10.0  # Tarmac neutral

        # Center balance: higher = more rear bias. 45-70%.
        center = 55.0 + ((50.0 - wd) / 10.0) * 10.0 - (pref * 2.0)
        center = clamp(center, 45.0, 70.0)

        self.front_accel = round(front_accel, 1)
        self.front_decel = round(front_decel, 1)
        self.rear_accel = round(rear_accel, 1)
        self.rear_decel = round(rear_decel, 1)
        self.center_balance = round(center, 1)
        self.handling_pref = pref
        self.track_type = tt
        self.diff_warnings = validate_diff(
            self.diff_profile,
            self.front_decel,
            self.rear_decel,
            self.center_balance,
            self.rear_accel,
        )
        return {
            "front_accel": self.front_accel,
            "front_decel": self.front_decel,
            "rear_accel": self.rear_accel,
            "rear_decel": self.rear_decel,
            "center_balance": self.center_balance,
        }

    def set_phase2_settings(
        self,
        brake_bias: float,
        front_toe: float,
    ) -> None:
        """Set Phase 2 advanced settings with safe ranges."""
        self.brake_bias = round(clamp(float(brake_bias), 45.0, 65.0), 1)
        self.front_toe = round(clamp(float(front_toe), -0.5, 0.5), 2)

    def set_phase3_settings(
        self,
        bump_stiffness: float,
        rebound_stiffness: float,
        track_type: int,
        rake_offset: float,
        handling_pref: int,
        rear_camber: float,
        caster: float,
        front_tire_psi: float = 28.0,
        rear_tire_psi: float = 26.0,
        final_drive: float = 3.5,
        diff_profile: str = "auto",
        entry_rotation: int = 2,
        exit_oversteer: int = 2,
        awd_bias: int = 2,
    ) -> None:
        """Set Phase 3 expert settings with safe ranges.

        Bump and rebound inputs are applied to the front axle and the rear
        values are scaled by the rear/front spring ratio so the heavier end
        of the car gets a stiffer damper.
        """
        bump_in = clamp(float(bump_stiffness), 1.0, 12.0)
        rebound_in = clamp(float(rebound_stiffness), 1.0, 12.0)
        if self.front_spring > 0:
            ratio = self.rear_spring / self.front_spring
        else:
            ratio = 1.0
        self.bump_front = round(clamp(bump_in, 1.0, 12.0), 1)
        self.bump_rear = round(clamp(bump_in * ratio, 1.0, 12.0), 1)
        self.rebound_front = round(clamp(rebound_in, 1.0, 12.0), 1)
        self.rebound_rear = round(clamp(rebound_in * ratio, 1.0, 12.0), 1)
        self.calculate_ride_heights(int(track_type), float(rake_offset))
        self.calculate_diff_settings(
            int(handling_pref),
            int(track_type),
            diff_profile=str(diff_profile),
            entry_rotation=int(entry_rotation),
            exit_oversteer=int(exit_oversteer),
            awd_bias=int(awd_bias),
        )
        self.rear_camber = round(clamp(float(rear_camber), -3.0, 0.0), 2)
        self.caster = round(clamp(float(caster), 4.0, 8.0), 1)
        self.front_tire_psi = round(clamp(float(front_tire_psi), 22.0, 35.0), 1)
        self.rear_tire_psi = round(clamp(float(rear_tire_psi), 22.0, 35.0), 1)
        self.final_drive = round(clamp(float(final_drive), 2.5, 5.0), 2)

    # --- Step 3: Adjustment logic ------------------------------------------

    def adjust_from_feedback(
        self,
        entry_understeer: int,
        exit_oversteer: int,
        mid_grip_loss: int,
        bump_harshness: int,
        high_speed_stability: int,
    ) -> None:
        """Apply driver feedback adjustments (ratings 1-3)."""
        self.front_arb = round(self.front_arb - (entry_understeer * 0.5), 2)
        self.rear_arb = round(self.rear_arb - (exit_oversteer * 0.5), 2)
        self.center_balance = round(clamp(self.center_balance + (mid_grip_loss * 2.0), 40.0, 85.0), 2)
        self.rear_toe = round(self.rear_toe + (exit_oversteer * 0.05), 2)
        self.front_aero = round(self.front_aero + (entry_understeer * 10.0), 2)
        self.bump_front = round(self.bump_front - (bump_harshness * 1.0), 2)
        self.bump_rear = round(self.bump_rear - (bump_harshness * 1.0), 2)

        # High speed stability: increase rear aero slightly if needed
        if high_speed_stability > 1:
            self.rear_aero = round(self.rear_aero + (high_speed_stability * 5.0), 2)

        # Keep values in platform ranges after feedback adjustments.
        self.bump_front = round(clamp(self.bump_front, 1.0, 12.0), 1)
        self.bump_rear = round(clamp(self.bump_rear, 1.0, 12.0), 1)

    # --- Step 4: Validation ------------------------------------------------

    def validate(self) -> List[str]:
        """Return a list of warnings for out-of-range values."""
        warnings: List[str] = []
        values = {
            "front_arb": self.front_arb,
            "rear_arb": self.rear_arb,
            "center_balance": self.center_balance,
            "front_camber": self.front_camber,
            "rear_toe": self.rear_toe,
            "front_toe": self.front_toe,
            "brake_bias": self.brake_bias,
            "front_accel": self.front_accel,
            "front_decel": self.front_decel,
            "rear_accel": self.rear_accel,
            "rear_decel": self.rear_decel,
            "bump_front": self.bump_front,
            "bump_rear": self.bump_rear,
            "rebound_front": self.rebound_front,
            "rebound_rear": self.rebound_rear,
            "ride_height_front": self.ride_height_front,
            "ride_height_rear": self.ride_height_rear,
            "rear_camber": self.rear_camber,
            "caster": self.caster,
            "front_tire_psi": self.front_tire_psi,
            "rear_tire_psi": self.rear_tire_psi,
            "final_drive": self.final_drive,
            "front_aero": self.front_aero,
            "rear_aero": self.rear_aero,
        }

        for name, val in values.items():
            lo, hi = VALIDATION_RANGES[name]
            if not (lo <= val <= hi):
                warnings.append(
                    f"WARNING: {name} = {val} is outside recommended range [{lo}, {hi}]"
                )
        return warnings

    # --- Step 6: Export ----------------------------------------------------

    def export_to_csv(self, filename: Optional[str] = None) -> str:
        """Export tuning values to CSV. Returns the filename written."""
        if filename is None:
            filename = f"car_tune_{int(self.weight)}_{int(self.hp)}.csv"

        rows = [
            ["Setting", "Value", "Unit"],
            ["Front Spring", self.front_spring, "kgf/mm"],
            ["Rear Spring", self.rear_spring, "kgf/mm"],
            ["Front ARB", self.front_arb, "N/m"],
            ["Rear ARB", self.rear_arb, "N/m"],
            ["Center Balance", self.center_balance, "%"],
            ["Front Camber", self.front_camber, "deg"],
            ["Rear Toe", self.rear_toe, "deg"],
            ["Brake Bias", self.brake_bias, "% front"],
            ["Front Toe", self.front_toe, "deg"],
            ["Front Accel", self.front_accel, "%"],
            ["Front Decel", self.front_decel, "%"],
            ["Rear Accel", self.rear_accel, "%"],
            ["Rear Decel", self.rear_decel, "%"],
            ["Bump Stiffness Front", self.bump_front, ""],
            ["Bump Stiffness Rear", self.bump_rear, ""],
            ["Rebound Stiffness Front", self.rebound_front, ""],
            ["Rebound Stiffness Rear", self.rebound_rear, ""],
            ["Ride Height Front", self.ride_height_front, "mm"],
            ["Ride Height Rear", self.ride_height_rear, "mm"],
            ["Front Tire Pressure", self.front_tire_psi, "psi"],
            ["Rear Tire Pressure", self.rear_tire_psi, "psi"],
            ["Rear Camber", self.rear_camber, "deg"],
            ["Caster", self.caster, "deg"],
            ["Final Drive", self.final_drive, ""],
            ["Front Aero", self.front_aero, "kgf"],
            ["Rear Aero", self.rear_aero, "kgf"],
        ]

        with open(filename, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerows(rows)

        return filename

    def display_table(self) -> None:
        """Print current tuning values in a formatted table."""
        print("\n" + "=" * 50)
        print(f"{'Setting':<20} {'Value':>12} {'Unit':>10}")
        print("-" * 50)
        print(f"{'Front Spring':<20} {self.front_spring:>12.2f} {'kgf/mm':>10}")
        print(f"{'Rear Spring':<20} {self.rear_spring:>12.2f} {'kgf/mm':>10}")
        print(f"{'Front ARB':<20} {self.front_arb:>12.2f} {'N/m':>10}")
        print(f"{'Rear ARB':<20} {self.rear_arb:>12.2f} {'N/m':>10}")
        print(f"{'Center Balance':<20} {self.center_balance:>12.2f} {'%':>10}")
        print(f"{'Front Camber':<20} {self.front_camber:>12.2f} {'deg':>10}")
        print(f"{'Rear Toe':<20} {self.rear_toe:>12.2f} {'deg':>10}")
        print(f"{'Brake Bias':<20} {self.brake_bias:>12.2f} {'% front':>10}")
        print(f"{'Front Toe':<20} {self.front_toe:>12.2f} {'deg':>10}")
        print(f"{'Front Accel':<20} {self.front_accel:>12.2f} {'%':>10}")
        print(f"{'Front Decel':<20} {self.front_decel:>12.2f} {'%':>10}")
        print(f"{'Rear Accel':<20} {self.rear_accel:>12.2f} {'%':>10}")
        print(f"{'Rear Decel':<20} {self.rear_decel:>12.2f} {'%':>10}")
        print(f"{'Bump Front':<20} {self.bump_front:>12.2f} {'':>10}")
        print(f"{'Bump Rear':<20} {self.bump_rear:>12.2f} {'':>10}")
        print(f"{'Rebound Front':<20} {self.rebound_front:>12.2f} {'':>10}")
        print(f"{'Rebound Rear':<20} {self.rebound_rear:>12.2f} {'':>10}")
        print(f"{'Ride Height Front':<20} {self.ride_height_front:>12.2f} {'mm':>10}")
        print(f"{'Ride Height Rear':<20} {self.ride_height_rear:>12.2f} {'mm':>10}")
        print(f"{'Front Tire PSI':<20} {self.front_tire_psi:>12.2f} {'psi':>10}")
        print(f"{'Rear Tire PSI':<20} {self.rear_tire_psi:>12.2f} {'psi':>10}")
        print(f"{'Rear Camber':<20} {self.rear_camber:>12.2f} {'deg':>10}")
        print(f"{'Caster':<20} {self.caster:>12.2f} {'deg':>10}")
        print(f"{'Final Drive':<20} {self.final_drive:>12.2f} {'':>10}")
        print(f"{'Front Aero':<20} {self.front_aero:>12.2f} {'kgf':>10}")
        print(f"{'Rear Aero':<20} {self.rear_aero:>12.2f} {'kgf':>10}")
        print("=" * 50)
