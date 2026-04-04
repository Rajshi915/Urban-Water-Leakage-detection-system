

import os
import pandas as pd
import numpy as np
from typing import Optional


TRAINING_DATA_FILE = "data/processed/enhanced_training_data.csv"


def engineer_enhanced_features(df: pd.DataFrame) -> pd.DataFrame:
    
    df = df.copy()

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    df = add_pressure_features(df)
    df = add_flow_features(df)
    df = add_weather_features(df)
    df = add_satellite_features(df)
    df = add_pipeline_features(df)
    df = add_interaction_features(df)
    df = add_contextual_features(df)
    df = add_derived_features(df)  # NEW: consolidated derived features

    df = df.dropna()
    df = df.reset_index(drop=True)

    os.makedirs("data/processed", exist_ok=True)
    df.to_csv(TRAINING_DATA_FILE, index=False)
    print(f"Enhanced features created: {len(df)} records saved to {TRAINING_DATA_FILE}")

    return df


def add_pressure_features(df: pd.DataFrame) -> pd.DataFrame:
    
    df["pressure_drop_rate"] = df["pressure"].diff()
    df["pressure_drop_5min"] = df["pressure"] - df["pressure"].shift(5)
    df["pressure_drop_10min"] = df["pressure"] - df["pressure"].shift(10)

    df["pressure_rolling_mean_5"] = df["pressure"].rolling(5).mean()
    df["pressure_rolling_std_5"] = df["pressure"].rolling(5).std()
    df["pressure_rolling_mean_10"] = df["pressure"].rolling(10).mean()

    df["pressure_z_score"] = (df["pressure"] - df["pressure"].rolling(20).mean()) / df["pressure"].rolling(20).std()

    df["pressure_below_threshold"] = (df["pressure"] < 30).astype(int)
    df["pressure_sudden_drop"] = (df["pressure_drop_rate"] < -10).astype(int)

    # NEW: Average pressure last 5 minutes (alias for clarity)
    df["avg_pressure_last_5min"] = df["pressure_rolling_mean_5"]

    return df


def add_flow_features(df: pd.DataFrame) -> pd.DataFrame:
    
    df["flow_change"] = df["flow"].diff()
    df["flow_change_5min"] = df["flow"] - df["flow"].shift(5)

    df["flow_rolling_mean_5"] = df["flow"].rolling(5).mean()
    df["flow_rolling_std_5"] = df["flow"].rolling(5).std()
    df["flow_rolling_mean_10"] = df["flow"].rolling(10).mean()

    df["flow_spike_ratio"] = df["flow"] / df["flow_rolling_mean_5"]
    df["flow_spike"] = (df["flow_spike_ratio"] > 1.5).astype(int)

    df["flow_z_score"] = (df["flow"] - df["flow"].rolling(20).mean()) / df["flow"].rolling(20).std()

    avg_flow = df["flow"].mean()
    df["flow_anomaly"] = ((df["flow"] < avg_flow * 0.5) | (df["flow"] > avg_flow * 1.5)).astype(int)

    # NEW: Flow variance over last 10 minutes
    df["flow_variance_last_10min"] = df["flow"].rolling(10).var()

    # NEW: Average flow last 5 minutes (alias for clarity)
    df["avg_flow_last_5min"] = df["flow_rolling_mean_5"]

    return df


def add_weather_features(df: pd.DataFrame) -> pd.DataFrame:
    
    df["rain_recent"] = (df["rain_last_hour"] > 0).astype(int)
    df["rain_heavy"] = (df["rain_last_hour"] > 10).astype(int)

    df["temp_pressure_interaction"] = df["temperature"] * df["pressure"]
    df["humidity_flow_interaction"] = df["humidity"] * df["flow"]

    df["is_rainy_season"] = df["rain_last_hour"].apply(lambda x: 1 if x > 0 else 0)

   
    if "rain_24h" in df.columns:
        df["rain_last_24h"] = df["rain_24h"]
    else:
        df["rain_last_24h"] = df["rain_last_hour"].rolling(min_periods=1, window=1440).sum()

    return df


def add_satellite_features(df: pd.DataFrame) -> pd.DataFrame:
    """Satellite-derived features."""
    df["high_soil_moisture"] = (df["soil_moisture"] > -10).astype(int)
    df["soil_moisture_spike"] = ((df["soil_moisture"] - df["soil_moisture"].shift(5)) > 5).astype(int)

    df["vegetation_dense"] = (df["ndvi"] > 0.5).astype(int)
    df["vegetation_sparse"] = (df["ndvi"] < 0.2).astype(int)

    df["moisture_pressure_anomaly"] = (
        (df["soil_moisture"] > -5) & (df["pressure"] < 30)
    ).astype(int)

    # NEW: Soil moisture trend (rate of change over last 5 readings)
    df["soil_moisture_trend"] = df["soil_moisture"].diff(5) / 5.0

    # NEW: Moisture anomaly — high moisture + no rain = suspicious
    df["moisture_anomaly"] = (
        (df["soil_moisture"] > -8) & (df["rain_last_hour"] < 1)
    ).astype(int)

    return df


def add_pipeline_features(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline-specific features."""
    df["old_pipeline"] = (df["pipeline_age"] > 20).astype(int)
    df["high_traffic_area"] = (df["population_density"] > 1000).astype(int)

    material_risk = {"CI": 1.2, "DI": 1.0, "PVC": 0.8, "HDPE": 0.7}
    df["material_risk_factor"] = df["pipe_material"].map(material_risk).fillna(1.0)

    df["diameter_risk"] = df["pipe_diameter"].apply(lambda x: 1.5 if x < 150 else 1.0)

    df["combined_pipeline_risk"] = df["old_pipeline"] * df["material_risk_factor"] * df["diameter_risk"]

    return df


def add_interaction_features(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-feature interactions."""
    df["flow_pressure_ratio"] = df["flow"] / (df["pressure"] + 1)
    df["flow_pressure_product"] = df["flow"] * df["pressure"]

    df["pressure_humidity"] = df["pressure"] * df["humidity"] / 100
    df["flow_temperature"] = df["flow"] * df["temperature"]

    df["anomaly_score_combined"] = (
        df.get("pressure_z_score", 0).fillna(0).abs() +
        df.get("flow_z_score", 0).fillna(0).abs() +
        df.get("flow_spike_ratio", 1).fillna(1).clip(0, 3) - 1
    )

    return df


def add_contextual_features(df: pd.DataFrame) -> pd.DataFrame:
    """Context-aware features for leak/theft/contamination detection."""
    # Leak indicator: pressure dropping + flow increasing + wet soil
    df["leak_indicator"] = (
        (df["pressure_drop_rate"] < -5) &
        (df["flow_change"] > 0) &
        (df["soil_moisture"] > -10)
    ).astype(int)

    # Theft indicator: sudden flow drop + pressure stays normal
    df["theft_indicator"] = (
        (df["flow_change"] < -5) &
        (df["pressure"].between(30, 60))
    ).astype(int)

    # Contamination indicator: bad water quality
    df["contamination_indicator"] = (
        (df["ph"] < 6.5) | (df["ph"] > 8.5) |
        (df["turbidity"] > 5)
    ).astype(int)

    # Add dissolved_oxygen check if available
    if "dissolved_oxygen" in df.columns:
        df["contamination_indicator"] = (
            df["contamination_indicator"] | (df["dissolved_oxygen"] < 5)
        ).astype(int)

    df["leak_pressure_only"] = ((df["pressure"] < 30) & (df["rain_last_hour"] < 5)).astype(int)

    # NEW: Wet soil + pressure drop -> Leak ; Dry soil + pressure drop -> Theft
    df["leak_vs_theft_signal"] = np.where(
        (df["pressure"] < 35) & (df["soil_moisture"] > -10) & (df["rain_last_hour"] < 2),
        1,  # Leak signal
        np.where(
            (df["flow_change"] < -5) & (df["soil_moisture"] < -12),
            2,  # Theft signal
            0   # Neither
        )
    )

    return df


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Consolidated derived features as recommended by production-ready pipeline."""
    df = df.copy()

    # Time-based features
    df["pressure_diff"] = df["pressure"].diff().fillna(0)
    df["flow_diff"] = df["flow"].diff().fillna(0)

    # Rolling stats (very important for pattern detection)
    df["pressure_roll_mean"] = df["pressure"].rolling(window=5).mean().fillna(method="bfill")
    df["flow_roll_mean"] = df["flow"].rolling(window=5).mean().fillna(method="bfill")

    # Ratios (pattern detection)
    df["flow_ratio"] = df["flow"] / (df["flow_roll_mean"] + 1e-5)
    df["pressure_ratio"] = df["pressure"] / (df["pressure_roll_mean"] + 1e-5)

    # Environmental context flags
    df["rain_flag"] = (df["rain_last_hour"] > 0).astype(int)
    df["soil_high"] = (df["soil_moisture"] > -10).astype(int)

    return df


def load_engineered_data() -> Optional[pd.DataFrame]:
    """Loads the enhanced training data."""
    if not os.path.exists(TRAINING_DATA_FILE):
        print(f"No engineered data found at {TRAINING_DATA_FILE}")
        return None

    df = pd.read_csv(TRAINING_DATA_FILE)
    print(f"Loaded {len(df)} enhanced records")
    return df


def get_feature_names() -> list:
    
    return [
       
        "pressure_drop_rate", "pressure_drop_5min", "pressure_rolling_mean_5",
        "pressure_rolling_std_5", "pressure_z_score", "pressure_below_threshold",
        "pressure_sudden_drop", "avg_pressure_last_5min",
        
        "flow_change", "flow_rolling_mean_5", "flow_spike_ratio", "flow_z_score",
        "flow_anomaly", "flow_variance_last_10min", "avg_flow_last_5min",
        
        "rain_recent", "rain_heavy", "rain_last_24h",
        "temp_pressure_interaction", "humidity_flow_interaction",
        
        "high_soil_moisture", "soil_moisture_trend", "moisture_anomaly",
        "vegetation_dense",
        
        "old_pipeline", "high_traffic_area", "combined_pipeline_risk",
        
        "flow_pressure_ratio", "anomaly_score_combined",
        
        "leak_indicator", "theft_indicator", "contamination_indicator",
        
        "leak_pressure_only", "leak_vs_theft_signal",
        
        "pressure_diff", "flow_diff", "pressure_roll_mean", "flow_roll_mean",
        "flow_ratio", "pressure_ratio", "rain_flag", "soil_high"
    ]


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        df = pd.read_csv(sys.argv[1])
    else:
        from features.synthetic_data_generator import generate_synthetic_data
        df = generate_synthetic_data(n_samples=5000)

    if df is not None:
        enhanced_df = engineer_enhanced_features(df)
        print(f"Feature engineering complete. Shape: {enhanced_df.shape}")
    else:
        print("No data available for feature engineering")