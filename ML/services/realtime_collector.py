

import os
import pandas as pd
from datetime import datetime
from services.weather_service import get_weather
from services.satellite_service import get_soil_moisture

REALTIME_CSV = "data/raw/realtime_readings.csv"

COLUMNS = [
    "timestamp", "flow", "pressure", "ph", "turbidity",
    "temperature", "humidity", "rain_last_hour", "soil_moisture",
    "lat", "lon"
]


def store_reading(sensor_data: dict, lat: float = 23.2599, lon: float = 77.4126):
    weather = get_weather(lat, lon)
    soil_moisture = get_soil_moisture(lat, lon)

    row = {
        "timestamp": datetime.now().isoformat(),
        "flow": sensor_data.get("flow", 0),
        "pressure": sensor_data.get("pressure", 0),
        "ph": sensor_data.get("ph", 0),
        "turbidity": sensor_data.get("turbidity", 0),
        "temperature": weather.get("temperature", 0),
        "humidity": weather.get("humidity", 0),
        "rain_last_hour": weather.get("rain_last_hour", 0),
        "soil_moisture": soil_moisture,
        "lat": lat,
        "lon": lon,
    }

    df_new = pd.DataFrame([row])

    if os.path.exists(REALTIME_CSV):
        df_new.to_csv(REALTIME_CSV, mode="a", header=False, index=False)
    else:
        os.makedirs(os.path.dirname(REALTIME_CSV), exist_ok=True)
        df_new.to_csv(REALTIME_CSV, index=False)

    return row


def get_collected_data() -> pd.DataFrame:
    if not os.path.exists(REALTIME_CSV):
        print("No real-time data collected yet. Send sensor readings via /predict first.")
        return None

    df = pd.read_csv(REALTIME_CSV)
    print(f"Loaded {len(df)} real-time readings from {REALTIME_CSV}.")
    return df


def get_data_summary():
    df = get_collected_data()
    if df is None:
        return {"status": "no_data", "count": 0}

    return {
        "status": "ready" if len(df) >= 100 else "collecting",
        "count": len(df),
        "columns": list(df.columns),
        "date_range": {
            "first": df["timestamp"].iloc[0],
            "last": df["timestamp"].iloc[-1],
        },
        "stats": {
            "flow": {"mean": df["flow"].mean(), "std": df["flow"].std()},
            "pressure": {"mean": df["pressure"].mean(), "std": df["pressure"].std()},
        }
    }
