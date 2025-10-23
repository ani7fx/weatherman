from collections import defaultdict
from statistics import mean

def summarize_three_days(forecast_json):
    # forecast_json["list"] is 3-hourly entries; group by date (YYYY-MM-DD)
    buckets = defaultdict(list)
    for item in forecast_json.get("list", []):
        date = item["dt_txt"][:10]  # "YYYY-MM-DD"
        buckets[date].append(item)

    # pick first 3 distinct dates
    dates = sorted(buckets.keys())[:3]
    days = []
    for d in dates:
        group = buckets[d]
        temps = [g["main"]["temp"] for g in group if "main" in g]
        winds = [g["wind"]["speed"] for g in group if "wind" in g]
        # rain volume in 3h bucket may be under g["rain"]["3h"]
        rains = [g.get("rain", {}).get("3h", 0.0) for g in group]
        days.append({
            "date": d,
            "avgTempC": round(mean(temps), 1) if temps else None,
            "maxWindMs": round(max(winds), 1) if winds else None,
            "rainMm": round(sum(rains), 1)
        })
    return days

def make_advice(days):
    # Umbrella if any rain > 0 across 3 days
    bring = any((d.get("rainMm") or 0) > 0 for d in days)
    # Determine band from overall min/max temps seen
    temps = [d["avgTempC"] for d in days if d["avgTempC"] is not None]
    if temps:
        tmin, tmax = min(temps), max(temps)
    else:
        tmin, tmax = None, None
    band = None
    if tmax is not None:
        if tmax > 24:
            band = "Hot"
        elif tmin is not None and tmin < 8:
            band = "Cold"
        else:
            band = "Mild"
    return {
        "bringUmbrella": bring,
        "tempBand": band,
        "tempBandBasis": {"min": tmin, "max": tmax}
    }

# Map OpenWeather "components" to friendly labels and categories
_POLLUTANT_LABELS = {
    "pm2_5": "PM2.5", "pm10": "PM10", "o3": "Ozone (O₃)",
    "no2": "Nitrogen Dioxide (NO₂)", "so2": "Sulfur Dioxide (SO₂)", "co": "Carbon Monoxide (CO)"
}

_AQI_STATUS = {1: "Good", 2: "Fair", 3: "Moderate", 4: "Poor", 5: "Very Poor"}

def build_pollution_summary(air_json):
    # air_json: {"list":[{"main":{"aqi":1..5},"components":{...}}]}
    entry = (air_json.get("list") or [{}])[0]
    aqi = entry.get("main", {}).get("aqi")
    components = entry.get("components", {})
    status = _AQI_STATUS.get(aqi, "Unknown")

    elevated = []
    # Treat anything above "Good" (aqi > 1) as elevated (per brief)
    if aqi and aqi > 1:
        for k, v in components.items():
            label = _POLLUTANT_LABELS.get(k, k)
            elevated.append({
                "pollutant": label,
                "value": round(v, 2),
                "unit": "µg/m³",
                "category": status,
                "healthNote": _health_note(aqi, label)
            })
    return {"aqi": aqi, "status": status, "elevated": elevated}

def _health_note(aqi, label):
    if aqi == 2: return "Sensitive groups may notice mild symptoms outdoors."
    if aqi == 3: return "Consider reducing prolonged or heavy outdoor exertion."
    if aqi == 4: return "Limit outdoor activity; sensitive groups should stay indoors."
    if aqi == 5: return "Avoid outdoor activity; consider masks/filtration."
    return f"{label} levels are within good range."
