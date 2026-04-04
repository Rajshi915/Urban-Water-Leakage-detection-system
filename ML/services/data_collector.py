

import os
import json
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from services.weather_service import get_weather
from services.satellite_service import get_soil_moisture
from services.gis_service import get_pipeline_metadata
from services.water_quality_service import get_water_quality_data


DATA_DIR = "data/raw"
COLLECTED_DATA_FILE = f"{DATA_DIR}/multi_source_collected.csv"


COLUMNS = [
    "timestamp",
    "sensor_id",
    "lat", "lon",
    "flow", "pressure", "ph", "turbidity", "dissolved_oxygen",
    "temperature", "humidity", "rain_last_hour", "rain_24h",
    "soil_moisture", "ndvi", "vegetation_index",
    "elevation", "pipeline_age", "pipe_material", "pipe_diameter",
    "population_density",
    "label"
]


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def collect_from_all_sources(
    sensor_data: Dict,
    lat: float = 23.2599,
    lon: float = 77.4126,
    label: int = 0
) -> Dict:
    """
    Collects data from all available sources and merges into a single record.
    """
    timestamp = datetime.now().isoformat()
    sensor_id = sensor_data.get("sensor_id", "S001")

    weather = get_weather(lat, lon)

    soil_moisture = get_soil_moisture(lat, lon)

    pipeline_meta = get_pipeline_metadata(lat, lon)

    water_quality = get_water_quality_data(lat, lon)

    record = {
        "timestamp": timestamp,
        "sensor_id": sensor_id,
        "lat": lat,
        "lon": lon,
        "flow": sensor_data.get("flow", 0),
        "pressure": sensor_data.get("pressure", 0),
        "ph": sensor_data.get("ph", 7.0),
        "turbidity": sensor_data.get("turbidity", 1.0),
        "dissolved_oxygen": water_quality.get("dissolved_oxygen", 8.0),
        "temperature": weather.get("temperature", 25),
        "humidity": weather.get("humidity", 50),
        "rain_last_hour": weather.get("rain_last_hour", 0),
        "rain_24h": weather.get("rain_24h", 0),
        "soil_moisture": soil_moisture,
        "ndvi": pipeline_meta.get("ndvi", 0.3),
        "vegetation_index": pipeline_meta.get("vegetation_index", 0.3),
        "elevation": pipeline_meta.get("elevation", 100),
        "pipeline_age": pipeline_meta.get("age_years", 10),
        "pipe_material": pipeline_meta.get("material", "CI"),
        "pipe_diameter": pipeline_meta.get("diameter_mm", 200),
        "population_density": pipeline_meta.get("population_density", 500),
        "label": label
    }

    return record


def store_multi_source_record(record: Dict):
    """Appends a single multi-source record to CSV."""
    ensure_data_dir()

    df_new = pd.DataFrame([record])

    if os.path.exists(COLLECTED_DATA_FILE):
        df_new.to_csv(COLLECTED_DATA_FILE, mode="a", header=False, index=False)
    else:
        df_new.to_csv(COLLECTED_DATA_FILE, index=False)

    print(f"Stored multi-source record: {record['timestamp']}")


def get_collected_multi_source_data() -> Optional[pd.DataFrame]:
    """Returns all collected multi-source data."""
    if not os.path.exists(COLLECTED_DATA_FILE):
        print("No multi-source data collected yet.")
        return None

    df = pd.read_csv(COLLECTED_DATA_FILE)
    print(f"Loaded {len(df)} multi-source records.")
    return df


def get_data_summary() -> Dict:
    """Returns summary of collected data."""
    df = get_collected_multi_source_data()
    if df is None:
        return {"status": "no_data", "count": 0}

    return {
        "status": "ready" if len(df) >= 100 else "collecting",
        "count": len(df),
        "columns": list(df.columns),
        "date_range": {
            "first": df["timestamp"].iloc[0] if len(df) > 0 else None,
            "last": df["timestamp"].iloc[-1] if len(df) > 0 else None,
        }
    }


if __name__ == "__main__":
    test_data = {
        "sensor_id": "S001",
        "flow": 35.5,
        "pressure": 45.0,
        "ph": 7.2,
        "turbidity": 1.5
    }

    record = collect_from_all_sources(test_data, label=0)
    print("Sample multi-source record:")
    for k, v in record.items():
        print(f"  {k}: {v}")