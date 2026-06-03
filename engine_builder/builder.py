"""Engine power / torque / PI estimator used by the Flask Engine Builder."""

from typing import Dict, List, Optional

from .constants import (
    ASPIRATION_MODIFIERS,
    ASPIRATION_TYPES,
    BOLT_ON_UPGRADES,
    ENGINE_SWAPS,
    PI_CLASSES,
)


def _classify_pi(pi: int) -> Dict[str, str]:
    for lo, hi, code, desc in PI_CLASSES:
        if lo <= pi <= hi:
            return {"code": code, "description": desc}
    return {"code": "?", "description": "Out of range"}


class EngineBuilder:
    """Estimate horsepower, torque, and PI impact from engine upgrades."""

    def __init__(
        self,
        current_hp: float = 300.0,
        current_torque: float = 350.0,
        displacement: float = 2.0,
        weight_kg: float = 1271.0,
        current_pi: int = 500,
        engine_swap: str = "stock",
        aspiration: str = "Naturally Aspirated",
        bolt_ons: Optional[List[str]] = None,
    ):
        self.current_hp = float(current_hp)
        self.current_torque = float(current_torque)
        self.displacement = float(displacement)
        self.weight_kg = float(weight_kg)
        self.current_pi = int(current_pi)

        if engine_swap not in ENGINE_SWAPS:
            engine_swap = "stock"
        self.engine_swap = engine_swap

        if aspiration not in ASPIRATION_TYPES:
            aspiration = "Naturally Aspirated"
        self.aspiration = aspiration

        self.bolt_ons: List[str] = [b for b in (bolt_ons or []) if b in BOLT_ON_UPGRADES]

    # ------------------------------------------------------------------
    def _swap_base_hp(self) -> float:
        swap = ENGINE_SWAPS[self.engine_swap]
        hp = swap.get("hp")
        return float(hp) if hp is not None else self.current_hp

    def _bolt_on_gain(self) -> int:
        forced = self.aspiration != "Naturally Aspirated"
        gain = 0
        for key in self.bolt_ons:
            up = BOLT_ON_UPGRADES[key]
            if up.get("forced_induction_only") and not forced:
                continue
            gain += int(up.get("hp_gain", 0))
        return gain

    # ------------------------------------------------------------------
    def calculate(self) -> Dict[str, object]:
        base_hp = self._swap_base_hp()
        bolt_on_gain = self._bolt_on_gain()
        estimated_hp = base_hp + bolt_on_gain

        asp = ASPIRATION_MODIFIERS[self.aspiration]
        estimated_torque = estimated_hp * 1.1 * float(asp["torque_mult"])

        # Power-to-weight in hp per tonne.
        power_to_weight = estimated_hp / self.weight_kg * 1000.0 if self.weight_kg > 0 else 0.0

        # Rough PI: +1 PI per 10 hp gained over current.
        pi_delta = int((estimated_hp - self.current_hp) // 10)
        pi_estimate = max(100, min(999, self.current_pi + pi_delta))
        pi_class = _classify_pi(pi_estimate)

        swap_name = str(ENGINE_SWAPS[self.engine_swap]["name"])
        applied_bolt_ons = []
        skipped_bolt_ons = []
        forced = self.aspiration != "Naturally Aspirated"
        for key in self.bolt_ons:
            up = BOLT_ON_UPGRADES[key]
            entry = {"key": key, "name": up["name"], "hp_gain": up.get("hp_gain", 0)}
            if up.get("forced_induction_only") and not forced:
                skipped_bolt_ons.append({**entry, "reason": "Requires forced induction"})
            else:
                applied_bolt_ons.append(entry)

        return {
            "engine_swap": self.engine_swap,
            "engine_swap_name": swap_name,
            "aspiration": self.aspiration,
            "displacement": round(self.displacement, 2),
            "base_hp": round(base_hp, 1),
            "bolt_on_gain": bolt_on_gain,
            "estimated_hp": round(estimated_hp, 1),
            "estimated_torque": round(estimated_torque, 1),
            "current_hp": round(self.current_hp, 1),
            "current_torque": round(self.current_torque, 1),
            "hp_delta": round(estimated_hp - self.current_hp, 1),
            "torque_delta": round(estimated_torque - self.current_torque, 1),
            "power_to_weight": round(power_to_weight, 1),
            "power_curve": str(asp["curve"]),
            "current_pi": self.current_pi,
            "pi_estimate": pi_estimate,
            "pi_class": pi_class["code"],
            "pi_description": pi_class["description"],
            "applied_bolt_ons": applied_bolt_ons,
            "skipped_bolt_ons": skipped_bolt_ons,
        }
