#!/usr/bin/env python3
"""Flask backend for the Forza Tuning Calculator."""

import csv
import io
from flask import Flask, jsonify, render_template, request, send_file

from forza_tune import ForzaTune, CAR_PRESETS, list_profiles
from engine_builder import (
    ASPIRATION_TYPES,
    BOLT_ON_UPGRADES,
    ENGINE_SWAPS,
    EngineBuilder,
)

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/presets")
def get_presets():
    return jsonify(CAR_PRESETS)


@app.route("/api/diff/profiles")
def get_diff_profiles():
    return jsonify(list_profiles())

@app.route("/engine-builder")
def engine_builder_page():
    return render_template(
        "engine_builder.html",
        engine_swaps=ENGINE_SWAPS,
        bolt_on_upgrades=BOLT_ON_UPGRADES,
        aspiration_types=ASPIRATION_TYPES,
    )


@app.route("/api/engine/options")
def engine_options():
    return jsonify({
        "engine_swaps": ENGINE_SWAPS,
        "bolt_on_upgrades": BOLT_ON_UPGRADES,
        "aspiration_types": ASPIRATION_TYPES,
    })


@app.route("/api/engine/calculate", methods=["POST"])
def engine_calculate():
    data = request.get_json(force=True) or {}
    builder = EngineBuilder(
        current_hp=float(data.get("current_hp", 300)),
        current_torque=float(data.get("current_torque", 350)),
        displacement=float(data.get("displacement", 2.0)),
        weight_kg=float(data.get("weight_kg", 1271)),
        current_pi=int(data.get("current_pi", 500)),
        engine_swap=str(data.get("engine_swap", "stock")),
        aspiration=str(data.get("aspiration", "Naturally Aspirated")),
        bolt_ons=list(data.get("bolt_ons", []) or []),
    )
    return jsonify(builder.calculate())


def _build_tuner(data):
    """Parse JSON inputs and return a fully-configured ForzaTune.

    Returns (tuner, expert_used, phase4_used).
    """
    weight = float(data.get("weight", 1271))
    weight_dist = float(data.get("weight_dist", 55))
    hp = float(data.get("hp", 300))
    stiffness_level = str(data.get("stiffness_level", "Moderate"))
    vehicle_type = str(data.get("vehicle_type", "Performance Car"))

    min_front = float(data.get("min_front", 0))
    max_front = float(data.get("max_front", 150))
    min_rear = float(data.get("min_rear", 0))
    max_rear = float(data.get("max_rear", 200))
    desired_front_pct = float(data.get("desired_front_pct", 50))
    desired_rear_pct = float(data.get("desired_rear_pct", 50))

    entry_understeer = int(data.get("entry_understeer", 1))
    exit_oversteer = int(data.get("exit_oversteer", 1))
    mid_grip_loss = int(data.get("mid_grip_loss", 1))
    bump_harshness = int(data.get("bump_harshness", 1))
    high_speed_stability = int(data.get("high_speed_stability", 1))

    brake_bias = float(data.get("brake_bias", 52))
    front_toe = float(data.get("front_toe", -0.2))
    handling_pref = int(data.get("handling_pref", 0))

    bump_stiffness = float(data.get("bump_stiffness", 5))
    rebound_stiffness = float(data.get("rebound_stiffness", 8))
    track_type = int(data.get("track_type", 1))
    rake_offset = float(data.get("rake_offset", 0))
    rear_camber = float(data.get("rear_camber", -1.2))
    caster = float(data.get("caster", 6))
    front_tire_psi = float(data.get("front_tire_psi", 28))
    rear_tire_psi = float(data.get("rear_tire_psi", 26))
    final_drive = float(data.get("final_drive", 3.5))

    diff_profile = str(data.get("diff_profile", "auto"))
    entry_rotation = int(data.get("entry_rotation", 2))
    exit_oversteer_slider = int(data.get("exit_oversteer_slider", 2))
    awd_bias = int(data.get("awd_bias", 2))

    expert_used = bool(data.get("expert_used", False))
    phase4_used = bool(data.get("phase4_used", False))

    tuner = ForzaTune(
        weight=weight, weight_dist=weight_dist, hp=hp,
        stiffness_level=stiffness_level, vehicle_type=vehicle_type,
    )
    if not expert_used:
        # Apply weight/vehicle/track-aware tire pressure baseline when user hasn't entered Expert.
        front_tire_psi, rear_tire_psi = tuner.recommended_tire_pressures(
            weight, vehicle_type, track_type,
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
        front_tire_psi,
        rear_tire_psi,
        final_drive,
        diff_profile=diff_profile,
        entry_rotation=entry_rotation,
        exit_oversteer=exit_oversteer_slider,
        awd_bias=awd_bias,
    )
    tuner.adjust_from_feedback(
        entry_understeer, exit_oversteer, mid_grip_loss,
        bump_harshness, high_speed_stability,
    )

    return tuner, expert_used, phase4_used


@app.route("/api/calculate", methods=["POST"])
def calculate():
    data = request.get_json(force=True)
    tuner, _expert_used, _phase4_used = _build_tuner(data)

    result = {
        "front_spring": tuner.front_spring,
        "rear_spring": tuner.rear_spring,
        "stiffness_level": tuner.stiffness_level,
        "stiffness_k": tuner.stiffness_k,
        "vehicle_type": tuner.vehicle_type,
        "front_arb": tuner.front_arb,
        "rear_arb": tuner.rear_arb,
        "center_balance": tuner.center_balance,
        "front_camber": tuner.front_camber,
        "rear_toe": tuner.rear_toe,
        "brake_bias": tuner.brake_bias,
        "front_toe": tuner.front_toe,
        "front_accel": tuner.front_accel,
        "front_decel": tuner.front_decel,
        "rear_accel": tuner.rear_accel,
        "rear_decel": tuner.rear_decel,
        "handling_pref": tuner.handling_pref,
        "bump_front": tuner.bump_front,
        "bump_rear": tuner.bump_rear,
        "rebound_front": tuner.rebound_front,
        "rebound_rear": tuner.rebound_rear,
        "ride_height_front": tuner.ride_height_front,
        "ride_height_rear": tuner.ride_height_rear,
        "track_type": tuner.track_type,
        "rake_offset": tuner.rake_offset,
        "rear_camber": tuner.rear_camber,
        "caster": tuner.caster,
        "front_tire_psi": tuner.front_tire_psi,
        "rear_tire_psi": tuner.rear_tire_psi,
        "recommended_front_psi": tuner.recommended_front_psi,
        "recommended_rear_psi": tuner.recommended_rear_psi,
        "final_drive": tuner.final_drive,
        "front_aero": tuner.front_aero,
        "rear_aero": tuner.rear_aero,
        "diff_profile": tuner.diff_profile,
        "diff_profile_name": tuner.diff_profile_name,
        "diff_notes": tuner.diff_notes,
        "entry_rotation": tuner.entry_rotation,
        "exit_oversteer_slider": tuner.exit_oversteer,
        "awd_bias": tuner.awd_bias,
        "diff_warnings": tuner.diff_warnings,
        "warnings": tuner.validate(),
    }
    return jsonify(result)


@app.route("/api/export", methods=["POST"])
def export_csv():
    data = request.get_json(force=True)
    tuner, expert_used, phase4_used = _build_tuner(data)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Setting", "Value", "Unit"])
    rows = [
        ["CORE", "", ""],
        ["Front Spring", tuner.front_spring, "kgf/mm"],
        ["Rear Spring", tuner.rear_spring, "kgf/mm"],
        ["Front ARB", tuner.front_arb, "N/m"],
        ["Rear ARB", tuner.rear_arb, "N/m"],
        ["Front Camber", tuner.front_camber, "deg"],
        ["Rear Toe", tuner.rear_toe, "deg"],
        ["", "", ""],
        ["ADVANCED", "", ""],
        ["Brake Bias", tuner.brake_bias, "% front"],
        ["Front Toe", tuner.front_toe, "deg"],
        ["", "", ""],
        ["DIFFERENTIAL", "", ""],
        ["Front Accel", tuner.front_accel, "%"],
        ["Front Decel", tuner.front_decel, "%"],
        ["Rear Accel", tuner.rear_accel, "%"],
        ["Rear Decel", tuner.rear_decel, "%"],
        ["Center Balance", tuner.center_balance, "%"],
    ]

    if expert_used:
        rows.extend([
            ["", "", ""],
            ["EXPERT", "", ""],
            ["Bump Stiffness Front", tuner.bump_front, ""],
            ["Bump Stiffness Rear", tuner.bump_rear, ""],
            ["Rebound Stiffness Front", tuner.rebound_front, ""],
            ["Rebound Stiffness Rear", tuner.rebound_rear, ""],
            ["Ride Height Front", tuner.ride_height_front, "mm"],
            ["Ride Height Rear", tuner.ride_height_rear, "mm"],
            ["Front Tire Pressure", tuner.front_tire_psi, "psi"],
            ["Rear Tire Pressure", tuner.rear_tire_psi, "psi"],
        ])

    if phase4_used:
        rows.extend([
            ["", "", ""],
            ["EXPERT+", "", ""],
            ["Rear Camber", tuner.rear_camber, "deg"],
            ["Caster", tuner.caster, "deg"],
            ["Final Drive", tuner.final_drive, ""],
        ])

    rows.extend([
        ["", "", ""],
        ["AERO", "", ""],
        ["Front Aero", tuner.front_aero, "kgf"],
        ["Rear Aero", tuner.rear_aero, "kgf"],
    ])

    writer.writerows(rows)

    buf.seek(0)
    filename = f"car_tune_{int(tuner.weight)}_{int(tuner.hp)}.csv"
    return send_file(
        io.BytesIO(buf.getvalue().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)
