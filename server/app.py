from flask import Flask, request, jsonify, send_from_directory
from services.openweather import fetch_forecast_by_city, fetch_air_pollution_by_coords
from services.transform import summarize_three_days, make_advice, build_pollution_summary
from services.packing_schema import PACKING_JSON_SCHEMA
from services.llm import generate_packing_list
from jsonschema import validate, ValidationError

import os, traceback

app = Flask(__name__, static_folder="client", static_url_path="")
app.config.update(PROPAGATE_EXCEPTIONS=True)


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.get("/api/forecast")
def api_forecast():
    city = request.args.get("city", "").strip()
    if not city or len(city) > 80:
        return jsonify({"error": "Invalid or missing 'city'"}), 400

    try:
        forecast = fetch_forecast_by_city(city)  # includes coords
        if not forecast:
            return jsonify({"error": "City not found"}), 404

        lat = forecast["city"]["coord"]["lat"]
        lon = forecast["city"]["coord"]["lon"]

        air = fetch_air_pollution_by_coords(lat, lon)
        days_summary = summarize_three_days(forecast)   # list of 3 day objects
        advice = make_advice(days_summary)               # umbrella + temp band
        pollution = build_pollution_summary(air)         # AQI + elevated pollutants

        payload = {
            "city": f'{forecast["city"]["name"]}, {forecast["city"].get("country","")}',
            "coords": {"lat": lat, "lon": lon},
            "advice": advice,
            "pollution": pollution,
            "days": days_summary,
            "meta": {"source": "OpenWeatherMap"}
        }
        return jsonify(payload)
    except Exception as e:
        return jsonify({"error": "Upstream error"}), 502
    
@app.post("/api/packing")
def api_packing():
    data = request.get_json(silent=True) or {}
    city = (data.get("city") or "").strip()
    prefs = data.get("preferences") or {}
    if not city:
        return jsonify({"error": "Missing 'city'"}), 400

    trip_len = max(1, int(prefs.get("tripLengthDays", 3)))
    prefs.update({
        "tripLengthDays": trip_len,
        "carryOnOnly": bool(prefs.get("carryOnOnly", False)),
        "activities": prefs.get("activities") or [],
        "healthConditions": prefs.get("healthConditions") or [],
        "tempSensitivity": prefs.get("tempSensitivity") or "normal",
        "notes": prefs.get("notes") or ""
    })

    try:
        # openweathermap api call
        forecast = fetch_forecast_by_city(city)
        if not forecast:
            return jsonify({"error": "City not found"}), 404
        lat = forecast["city"]["coord"]["lat"]; lon = forecast["city"]["coord"]["lon"]
        air = fetch_air_pollution_by_coords(lat, lon)

        # transforming to useful info
        days_summary = summarize_three_days(forecast)
        advice = make_advice(days_summary)
        pollution = build_pollution_summary(air)

        # 
        if os.getenv("PACKING_DIAG") == "1":
            return jsonify({
                "diag": True,
                "city": f'{forecast["city"]["name"]}, {forecast["city"].get("country","")}',
                "summary": {"tripLengthDays": trip_len, "carryOnOnly": prefs["carryOnOnly"]},
                "categories": [{"name":"Diagnostics","items":[{"name":"OK (skipped LLM)","quantity":1,"reason":"Set PACKING_DIAG=1"}]}],
                "warnings": []
            })

        # llm
        raw = generate_packing_list(
            schema=PACKING_JSON_SCHEMA,
            city=f'{forecast["city"]["name"]}, {forecast["city"].get("country","")}',
            preferences=prefs,
            forecast_days=days_summary,
            advice=advice,
            pollution=pollution
        )
        if not raw:
            return jsonify({"error": "LLM returned no content"}), 502

        try:
            validate(instance=raw, schema=PACKING_JSON_SCHEMA["schema"])
        except ValidationError as ve:
            return jsonify({"error": "Invalid LLM structure", "detail": str(ve)}), 502

        doc = _scale_quantities(raw, trip_len)
        if prefs["carryOnOnly"]:
            _apply_carry_on_constraints(doc)

        return jsonify({
            "city": f'{forecast["city"]["name"]}, {forecast["city"].get("country","")}',
            "summary": doc.get("summary"),
            "categories": doc.get("categories"),
            "warnings": doc.get("warnings", []),
            "meta": {"model": os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), "source": "OpenWeatherMap"}
        })
    except Exception as e:
        traceback.print_exc()  # print full stack in your terminal
        return jsonify({"error": "Upstream error", "detail": str(e)}), 502


def _scale_quantities(doc, trip_len):
    import math
    factor = max(1, trip_len)
    for cat in doc.get("categories", []):
        for item in cat.get("items", []):
            base = item.get("quantity", 0)
            # heuristic: toiletries & electronics don't scale much
            name = item.get("name","").lower()
            if any(k in name for k in ["toothpaste","charger","adapter","sunscreen","medication"]):
                q = base
            else:
                q = base * factor // 3 if factor > 3 else base * factor
            item["quantity"] = int(max(0, q))
    # update summary.tripLengthDays for transparency
    doc.setdefault("summary", {})["tripLengthDays"] = trip_len
    return doc


def _apply_carry_on_constraints(doc):
    # Remove bulky dupes; limit shoes to 2 pairs; suggest travel sizes
    for cat in doc.get("categories", []):
        if cat["name"].lower().startswith("clothing"):
            shoes = [i for i in cat["items"] if "shoe" in i["name"].lower()]
            # keep at most 2 pairs
            count = 0
            for i in shoes:
                remain = max(0, min(2 - count, i["quantity"]))
                count += remain
                i["quantity"] = remain
        if cat["name"].lower().startswith("toiletries"):
            for it in cat["items"]:
                it["reason"] += " (use travel sizes for carry-on)"
    # Add overall warning
    doc.setdefault("warnings", []).append("Carry-on constraints applied: bulky items limited.")


if __name__ == "__main__":
    app.run(debug=True)
