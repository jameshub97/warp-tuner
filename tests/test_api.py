"""API tests, including every bad input found when reviewing the app.

Before validation was added, text, nulls and NaN caused 500 errors, and
negative or huge values produced nonsense tunes (e.g. a negative spring rate)
with no warning. Each case below locks in the fix.
"""

import pytest


def test_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/engine-builder").status_code == 200


def test_presets_and_profiles(client):
    assert "track_race" in client.get("/api/presets").get_json()
    assert client.get("/api/diff/profiles").status_code == 200


def test_valid_tune(client):
    res = client.post("/api/calculate", json={"weight": 1300, "hp": 400, "weight_dist": 52})
    assert res.status_code == 200
    data = res.get_json()
    assert data["front_spring"] > 0 and data["rear_spring"] > 0
    assert isinstance(data["warnings"], list)


def test_empty_object_uses_defaults(client):
    res = client.post("/api/calculate", json={})
    assert res.status_code == 200
    assert res.get_json()["front_spring"] > 0


@pytest.mark.parametrize(
    "body, field",
    [
        ({"weight": "heavy"}, "weight"),
        ({"weight": None}, "weight"),
        ({"weight": -500}, "weight"),
        ({"weight": 1e308}, "weight"),
        ({"hp": 0}, "hp"),
        ({"weight_dist": 95}, "weight_dist"),
        ({"weight": True}, "weight"),
        ({"weight": [1300]}, "weight"),
        ({"entry_understeer": 2.5}, "entry_understeer"),
        ({"entry_understeer": 7}, "entry_understeer"),
        ({"brake_bias": 90}, "brake_bias"),
        ({"min_front": 200, "max_front": 100}, "min_front"),
        ({"stiffness_level": 5}, "stiffness_level"),
        ({"vehicle_type": "x" * 500}, "vehicle_type"),
        ({"expert_used": "yes"}, "expert_used"),
    ],
)
def test_bad_tune_input_is_a_clear_400(client, body, field):
    res = client.post("/api/calculate", json=body)
    assert res.status_code == 400
    data = res.get_json()
    assert data["field"] == field
    assert data["error"].startswith(field)


@pytest.mark.parametrize("raw", ['{"weight": NaN}', '{"weight": Infinity}', '{"weight": -Infinity}'])
def test_non_finite_numbers_are_rejected(client, raw):
    # Python's JSON parser accepts NaN and Infinity; browsers can't read them back.
    res = client.post("/api/calculate", data=raw, content_type="application/json")
    assert res.status_code == 400
    assert res.get_json()["field"] == "weight"


@pytest.mark.parametrize("raw", ["", "not json", "[1, 2, 3]", '"text"'])
def test_body_must_be_a_json_object(client, raw):
    res = client.post("/api/calculate", data=raw, content_type="application/json")
    assert res.status_code == 400
    assert res.get_json()["field"] == "body"


def test_oversized_request_is_refused(client):
    res = client.post("/api/calculate", data="x" * (70 * 1024), content_type="application/json")
    assert res.status_code == 413


def test_export_returns_csv_named_after_the_car(client):
    res = client.post("/api/export", json={"weight": 1280, "hp": 268})
    assert res.status_code == 200
    assert res.mimetype == "text/csv"
    assert "car_tune_1280_268.csv" in res.headers["Content-Disposition"]
    assert res.data.decode().startswith("Setting,Value,Unit")


def test_export_rejects_bad_input_instead_of_downloading_an_error(client):
    res = client.post("/api/export", json={"weight": "heavy"})
    assert res.status_code == 400
    assert res.mimetype == "application/json"


def test_engine_builder_valid(client):
    res = client.post("/api/engine/calculate", json={"current_hp": 300, "bolt_ons": []})
    assert res.status_code == 200
    assert res.get_json()["estimated_hp"] > 0


@pytest.mark.parametrize(
    "body, field",
    [
        ({"bolt_ons": "abc"}, "bolt_ons"),
        ({"bolt_ons": [1, 2]}, "bolt_ons"),
        ({"current_hp": "lots"}, "current_hp"),
        ({"current_pi": 1200}, "current_pi"),
        ({"displacement": 0}, "displacement"),
    ],
)
def test_bad_engine_input_is_a_clear_400(client, body, field):
    res = client.post("/api/engine/calculate", json=body)
    assert res.status_code == 400
    assert res.get_json()["field"] == field
