"""
Feature Engineering for AquaVision
Works with real-time collected data from the /predict endpoint.
Falls back to scada_data.csv only if no real-time data exists.
"""

import os
import pandas as pd

REALTIME_CSV = "data/raw/realtime_readings.csv"
FALLBACK_CSV = "data/raw/scada_data.csv"
OUTPUT_CSV = "data/processed/training_data.csv"

from typing import Optional

def engineer_features(input_csv: Optional[str] = None) -> pd.DataFrame:
    """
    Reads raw data and creates engineered features for model training.
    Prioritizes real-time collected data over any generated/downloaded datasets.
    """
    # Determine data source
    if input_csv:
        source = input_csv
    elif os.path.exists(REALTIME_CSV):
        source = REALTIME_CSV
        print(f"Using real-time collected data: {REALTIME_CSV}")
    elif os.path.exists(FALLBACK_CSV):
        print(f"WARNING: No real-time data found. Falling back to {FALLBACK_CSV}")
        print("Send sensor readings via /predict to collect real data.")
        source = FALLBACK_CSV
    else:
        print("ERROR: No data available for training.")
        print("Start collecting real-time data by sending sensor readings via the /predict endpoint.")
        return None

    df = pd.read_csv(source)
    print(f"Loaded {len(df)} records from {source}")

    # Core features
    df["pressure_drop"] = df["pressure"].diff()
    df["flow_change"] = df["flow"].diff()
    df["flow_pressure_ratio"] = df["flow"] / df["pressure"]

    # Rolling averages
    df["flow_avg"] = df["flow"].rolling(5).mean()
    df["pressure_avg"] = df["pressure"].rolling(5).mean()

    # Additional real-time features (if available from API data)
    if "temperature" in df.columns:
        df["temp_pressure_interaction"] = df["temperature"] * df["pressure"]
    if "humidity" in df.columns:
        df["humidity_flow_interaction"] = df["humidity"] * df["flow"]
    if "soil_moisture" in df.columns:
        df["moisture_anomaly"] = (df["soil_moisture"] > -10).astype(int)

    df = df.dropna()

    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    df.to_csv(OUTPUT_CSV, index=False)
    print(f"Features created: {len(df)} records saved to {OUTPUT_CSV}")

    return df


if __name__ == "__main__":
    engineer_features()