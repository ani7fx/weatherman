import os, requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("OWM_API_KEY")
BASE = "https://api.openweathermap.org/data/2.5"

def _get(url, params):
    params["appid"] = API_KEY
    params["units"] = "metric"  # °C, m/s
    r = requests.get(url, params=params, timeout=5)
    r.raise_for_status()
    return r.json()

def fetch_forecast_by_city(city):
    # 5-day / 3-hour forecast
    url = f"{BASE}/forecast"
    data = _get(url, {"q": city})
    # Expect keys: city:{coord, name, country}, list:[{dt_txt, main, wind, rain, ...}]
    return data

def fetch_air_pollution_by_coords(lat, lon):
    url = f"{BASE}/air_pollution"
    # current air quality at coords; returns list with components & aqi 1..5
    data = _get(url, {"lat": lat, "lon": lon})
    return data
