#!/usr/bin/env python3
"""Flask backend for the Forza Tuning Calculator."""

import csv
import io
import os
import sys

from flask import Flask, jsonify, render_template, request, send_file

from forza_tune import ForzaTune, CAR_PRESETS, list_profiles
from engine_builder import (
    ASPIRATION_TYPES,
    BOLT_ON_UPGRADES,
    ENGINE_SWAPS,
    EngineBuilder,
)
from validation import ValidationError, parse_engine, parse_tune

# When packaged as a standalone app (PyInstaller), bundled files live in a
# temporary folder (sys._MEIPASS) rather than next to this file.
BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))

app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"))
# The largest real request is a few hundred bytes; refuse anything silly.
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024


@app.errorhandler(ValidationError)
def bad_input(error):
    return jsonify({"error": error.message, "field": error.field}), 400


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "request is too large"}), 413


def _json_body():
    # silent=True: malformed JSON becomes None, which validation turns into a 400.
    return request.get_json(force=True, silent=True)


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
    builder = EngineBuilder(**parse_engine(_json_body()))
    return jsonify(builder.calculate())


def _build_tuner(data):
    """Validate JSON inputs and return a fully-configured ForzaTune.

    Returns (tuner, expert_used, phase4_used). Raises ValidationError on bad input.
    """
    p = parse_tune(data)
    weight, weight_dist, hp = p["weight"], p["weight_dist"], p["hp"]
    vehicle_type = p["vehicle_type"]
    track_type = p["track_type"]
    front_tire_psi, rear_tire_psi = p["front_tire_psi"], p["rear_tire_psi"]
    expert_used, phase4_used = p["expert_used"], p["phase4_used"]

    tuner = ForzaTune(
        weight=weight, weight_dist=weight_dist, hp=hp,
        stiffness_level=p["stiffness_level"], vehicle_type=vehicle_type,
    )
    if not expert_used:
        # Apply weight/vehicle/track-aware tire pressure baseline when user hasn't entered Expert.
        front_tire_psi, rear_tire_psi = tuner.recommended_tire_pressures(
            weight, vehicle_type, track_type,
        )
    tuner.calculate_aero(
        p["min_front"], p["max_front"], p["min_rear"], p["max_rear"],
        p["desired_front_pct"], p["desired_rear_pct"],
    )
    tuner.set_phase2_settings(p["brake_bias"], p["front_toe"])
    tuner.set_phase3_settings(
        p["bump_stiffness"],
        p["rebound_stiffness"],
        track_type,
        p["rake_offset"],
        p["handling_pref"],
        p["rear_camber"],
        p["caster"],
        front_tire_psi,
        rear_tire_psi,
        p["final_drive"],
        diff_profile=p["diff_profile"],
        entry_rotation=p["entry_rotation"],
        exit_oversteer=p["exit_oversteer_slider"],
        awd_bias=p["awd_bias"],
    )
    tuner.adjust_from_feedback(
        p["entry_understeer"], p["exit_oversteer"], p["mid_grip_loss"],
        p["bump_harshness"], p["high_speed_stability"],
    )

    return tuner, expert_used, phase4_used


@app.route("/api/calculate", methods=["POST"])
def calculate():
    tuner, _expert_used, _phase4_used = _build_tuner(_json_body())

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
    tuner, expert_used, phase4_used = _build_tuner(_json_body())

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
    # Run locally with: python run.py (opens your browser). This keeps working too.
    from run import main

    main()
