"""
Satellite / Soil Moisture Service for AquaVision
Uses Open-Meteo ERA5 reanalysis data — FREE, NO API KEY required.
Provides soil moisture data equivalent to Sentinel-1/SMAP satellite data.
"""

import requests
from config import DEFAULT_LAT, DEFAULT_LON


def get_soil_moisture(lat=None, lon=None):
    """
    Gets current soil moisture from Open-Meteo API.
    Uses ERA5 reanalysis data (same underlying source as satellite products).
    FREE — no API key or Earth Engine setup required.

    Returns: VV-like scale value for backwards compatibility with existing code.
        - Values > -10 = wet soil (potential leak signal)
        - Values < -15 = dry soil (normal or theft)
    """
    lat = lat or DEFAULT_LAT
    lon = lon or DEFAULT_LON

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "soil_moisture_0_to_7cm",
        "timezone": "auto",
        "forecast_days": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=8)
        if response.status_code != 200:
            print(f"Soil moisture API error: {response.status_code}")
            return -15.0

        data = response.json()
        hourly = data.get("hourly", {})
        moisture_vals = hourly.get("soil_moisture_0_to_7cm", [])

        if moisture_vals:
            # Get latest non-null value
            for val in reversed(moisture_vals):
                if val is not None:
                    # Convert from m³/m³ (0.05-0.45) to VV-like scale (-25 to +5)
                    # This maintains backward compatibility with existing thresholds
                    vv_scale = (val - 0.30) * 50  # 0.1→-10, 0.3→0, 0.4→+5
                    return round(vv_scale, 2)

        return -15.0

    except Exception as e:
        print(f"Soil moisture fetch failed: {e}")
        return -15.0


def get_soil_moisture_raw(lat=None, lon=None):
    """
    Gets raw soil moisture in m³/m³ units.
    Useful for display and analysis.
    """
    lat = lat or DEFAULT_LAT
    lon = lon or DEFAULT_LON

    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "soil_moisture_0_to_7cm,soil_moisture_7_to_28cm",
        "timezone": "auto",
        "forecast_days": 1,
    }

    try:
        response = requests.get(url, params=params, timeout=8)
        response.raise_for_status()
        data = response.json()
        hourly = data.get("hourly", {})

        surface = hourly.get("soil_moisture_0_to_7cm", [])
        deep = hourly.get("soil_moisture_7_to_28cm", [])

        latest_surface = next((v for v in reversed(surface) if v is not None), 0.15)
        latest_deep = next((v for v in reversed(deep) if v is not None), 0.20)

        return {
            "surface_moisture_m3m3": round(latest_surface, 4),
            "deep_moisture_m3m3": round(latest_deep, 4),
            "source": "open-meteo-era5",
        }

    except Exception as e:
        print(f"Raw soil moisture fetch failed: {e}")
        return {
            "surface_moisture_m3m3": 0.15,
            "deep_moisture_m3m3": 0.20,
            "source": "fallback",
        }
