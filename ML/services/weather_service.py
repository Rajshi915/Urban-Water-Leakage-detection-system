"""
Weather Service for AquaVision
Uses Open-Meteo API — FREE, NO API KEY required.
Provides both real-time and historical weather data.
"""

import requests
from config import DEFAULT_LAT, DEFAULT_LON


def get_weather(lat=None, lon=None):
    """
    Gets current weather from Open-Meteo API.
    FREE — no API key required.
    Falls back to safe defaults on error.
    """
    lat = lat or DEFAULT_LAT
    lon = lon or DEFAULT_LON

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,precipitation",
        "timezone": "auto",
        "forecast_days": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=8)
        if response.status_code != 200:
            print(f"Weather API error: {response.status_code}")
            return _fallback_weather()

        data = response.json()
        current = data.get("current", {})

        return {
            "temperature": current.get("temperature_2m", 25),
            "humidity": current.get("relative_humidity_2m", 50),
            "rain_last_hour": current.get("precipitation", 0),
            "source": "open-meteo",
        }
    except Exception as e:
        print(f"Weather fetch failed: {e}")
        return _fallback_weather()


def _fallback_weather():
    """Returns safe defaults when API is unavailable."""
    import random
    return {
        "temperature": round(random.uniform(22, 32), 1),
        "humidity": round(random.uniform(40, 70), 1),
        "rain_last_hour": 0,
        "source": "fallback",
    }
