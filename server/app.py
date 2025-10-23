from flask import Flask, request, jsonify, send_from_directory
from services.openweather import fetch_forecast_by_city, fetch_air_pollution_by_coords
from services.transform import summarize_three_days, make_advice, build_pollution_summary
import os

app = Flask(__name__, static_folder="client", static_url_path="")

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
        # For coursework, returning generic errors is fine; log e in real life.
        return jsonify({"error": "Upstream error"}), 502

if __name__ == "__main__":
    app.run(debug=True)
