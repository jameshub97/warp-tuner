"""Unit tests for the tuning maths."""

import pytest

from engine_builder import EngineBuilder
from forza_tune import CAR_PRESETS, ForzaTune


def springs(**kwargs):
    tune = ForzaTune(**kwargs)
    return tune.calculate_springs()


def test_spring_formula_matches_documented_example():
    # 1271 kg, 55% front, Moderate (K = 0.25): 1271 * 0.55 * 0.25 * 0.394 = 68.86
    front, rear = springs(weight=1271, weight_dist=55, stiffness_level="Moderate")
    assert front == pytest.approx(68.9, abs=0.05)
    assert rear == pytest.approx(56.3, abs=0.05)


def test_heavier_car_gets_stiffer_springs():
    light = springs(weight=1000)
    heavy = springs(weight=2000)
    assert heavy[0] > light[0] and heavy[1] > light[1]


def test_front_heavy_car_gets_stiffer_front_springs():
    front, rear = springs(weight_dist=62)
    assert front > rear


def test_stiffness_presets_are_in_order():
    order = ["Very Soft", "Soft", "Moderate", "Stiff", "Very Stiff"]
    fronts = [springs(stiffness_level=level)[0] for level in order]
    assert fronts == sorted(fronts)


def test_unknown_stiffness_and_vehicle_type_fall_back_safely():
    tune = ForzaTune(stiffness_level="Rock Hard", vehicle_type="Hovercraft")
    assert tune.stiffness_level == "Moderate"
    assert tune.vehicle_type == "Performance Car"


@pytest.mark.parametrize("pct, expected", [(0, 50.0), (50, 100.0), (100, 150.0)])
def test_aero_interpolates_between_min_and_max(pct, expected):
    tune = ForzaTune()
    front, _rear = tune.calculate_aero(50, 150, 0, 100, pct, 0)
    assert front == expected


@pytest.mark.parametrize("key", sorted(CAR_PRESETS))
def test_every_preset_gives_positive_springs_and_no_warnings(key):
    preset = CAR_PRESETS[key]
    tune = ForzaTune(
        weight=preset["weight"],
        weight_dist=preset["weight_dist"],
        hp=preset["hp"],
        stiffness_level=preset["recommended_stiffness"],
        vehicle_type=preset["vehicle_type"],
    )
    front, rear = tune.calculate_springs()
    assert front > 0 and rear > 0
    assert tune.validate() == []


def test_engine_builder_ignores_unknown_upgrades_and_swaps():
    builder = EngineBuilder(engine_swap="warp-drive", bolt_ons=["not-a-real-part"])
    assert builder.engine_swap == "stock"
    assert builder.bolt_ons == []
