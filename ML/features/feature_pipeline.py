"""
Feature Pipeline and Real-time Buffer for AquaVision.
Ensures consistency between training and inference.

This is the SINGLE SOURCE OF TRUTH for feature engineering.
Both train.py and hybrid_model.py use this pipeline.
"""

import pandas as pd
import numpy as np
from collections import deque


class FeaturePipeline:
    def __init__(self):
        self.feature_columns = [
            # Base sensor readings
            "flow", "pressure", "ph", "turbidity", "dissolved_oxygen",
            "temperature", "humidity", "rain_last_hour", "soil_moisture",
            "ndvi", "pipeline_age", "pipe_diameter", "population_density",
            # Rate-of-change features
            "pressure_diff", "flow_diff", "pressure_drop",
            # Rolling statistics
            "pressure_roll_mean", "flow_roll_mean",
            # Ratio features
            "flow_ratio", "pressure_ratio",
            # Physics-based leak/theft/contamination signals
            "pressure_drop_rate", "flow_change", "flow_spike_ratio",
            "pressure_z_score", "flow_z_score",
            "leak_indicator", "contamination_indicator",
            # Stability and sanity checks
            "negative_pressure", "flow_stability", "is_stable_flow",
            # Theft-specific indicators
            "soil_dry", "steady_flow", "is_pressure_drop",
            # Time-based signals (optional)
            "time_of_day", "peak_hours",
            # Environmental flags
            "rain_flag", "soil_high",
            # New Predictive Features
            "pressure_variance", "flow_variance", "stress_index",
            "anomaly_flag", "anomaly_count_rolling", "pressure_trend",
            "time_since_last_anomaly", "rolling_flow_mean",
            "pressure_min_last_window", "flow_stability_flag"
        ]

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Applies feature engineering with physics-based leak detection signals."""
        df = df.copy()

        # ── Rate of Change ──────────────────────────────────
        df["pressure_diff"] = df["pressure"].diff().fillna(0)
        df["flow_diff"] = df["flow"].diff().fillna(0)
        df["pressure_drop"] = df["pressure"].diff().fillna(0)

        # ── Rolling Statistics ──────────────────────────────
        window = 5
        df["pressure_roll_mean"] = df["pressure"].rolling(window=window, min_periods=1).mean()
        df["flow_roll_mean"] = df["flow"].rolling(window=window, min_periods=1).mean()

        # ── Ratio Features ──────────────────────────────────
        eps = 1e-5
        df["flow_ratio"] = df["flow"] / (df["flow_roll_mean"] + eps)
        df["pressure_ratio"] = df["pressure"] / (df["pressure_roll_mean"] + eps)

        # ── LEAK-CRITICAL: Pressure Drop Rate ───────────────
        # How fast pressure is falling (negative = dropping)
        df["pressure_drop_rate"] = df["pressure"].diff().fillna(0)

        # ── LEAK-CRITICAL: Flow Change ──────────────────────
        # Absolute flow deviation from rolling mean
        df["flow_change"] = df["flow"] - df["flow_roll_mean"]

        # ── LEAK-CRITICAL: Flow Spike Ratio ─────────────────
        # >1 means flow is above average (leak signal)
        # <1 means flow is below average (theft signal)
        df["flow_spike_ratio"] = df["flow"] / (df["flow_roll_mean"] + eps)

        # ── Stability / Sanity Features ─────────────────────
        df["negative_pressure"] = (df["pressure"] < 0).astype(int)
        df["flow_stability"] = df["flow"].rolling(window=window, min_periods=1).std().fillna(0)
        df["is_stable_flow"] = (df["flow_stability"] < 2).astype(int)

        # ── Theft indicators ───────────────────────────────
        df["soil_dry"] = (df["soil_moisture"] < -15).astype(int)
        df["steady_flow"] = (df["flow_stability"] < 2).astype(int)
        df["is_pressure_drop"] = (df["pressure_drop"] < -3).astype(int)

        # ── Time-of-day signals (optional) ─────────────────
        if "timestamp" in df.columns:
            ts = pd.to_datetime(df["timestamp"], errors="coerce")
            df["time_of_day"] = ts.dt.hour.fillna(0).astype(int)
            df["peak_hours"] = df["time_of_day"].isin([5, 6, 7, 18, 19, 20]).astype(int)
        else:
            df["time_of_day"] = 0
            df["peak_hours"] = 0

        # ── Z-Scores (deviation from rolling norm) ──────────
        pressure_roll_std = df["pressure"].rolling(window=window, min_periods=1).std().fillna(1)
        flow_roll_std = df["flow"].rolling(window=window, min_periods=1).std().fillna(1)
        df["pressure_z_score"] = (df["pressure"] - df["pressure_roll_mean"]) / (pressure_roll_std + eps)
        df["flow_z_score"] = (df["flow"] - df["flow_roll_mean"]) / (flow_roll_std + eps)

        # ── Composite Indicators ────────────────────────────
        # Leak: pressure dropping AND flow spiking
        df["leak_indicator"] = (
            (df["pressure_drop_rate"] < -2) &
            (df["flow_spike_ratio"] > 1.15)
        ).astype(int)

        # Contamination: water quality out of range
        ph_bad = (df["ph"] < 6.5) | (df["ph"] > 8.5) if "ph" in df.columns else pd.Series(False, index=df.index)
        turb_bad = df["turbidity"] > 5 if "turbidity" in df.columns else pd.Series(False, index=df.index)
        do_bad = df["dissolved_oxygen"] < 5 if "dissolved_oxygen" in df.columns else pd.Series(False, index=df.index)
        df["contamination_indicator"] = (ph_bad | turb_bad | do_bad).astype(int)

        # ── Environmental Flags ─────────────────────────────
        rain_col = "rain_last_hour" if "rain_last_hour" in df.columns else "rainfall"
        if rain_col in df.columns:
            df["rain_flag"] = (df[rain_col] > 0).astype(int)
        else:
            df["rain_flag"] = 0

        if "soil_moisture" in df.columns:
            df["soil_high"] = (df["soil_moisture"] > -5).astype(int)
        else:
            df["soil_high"] = 0

        # ── PREDICTIVE LAYER FEATURES ───────────────────────
        window = 5
        df["pressure_variance"] = df["pressure"].rolling(window=window).var().fillna(0)
        df["flow_variance"] = df["flow"].rolling(window=window).var().fillna(0)
        df["stress_index"] = df["pressure_variance"] * df["flow_variance"]
        df["pressure_trend"] = df["pressure"].diff().rolling(window=window).mean().fillna(0)
        df["rolling_flow_mean"] = df["flow"].rolling(window=10).mean().fillna(df["flow"])
        df["pressure_min_last_window"] = df["pressure"].rolling(window=10).min().fillna(df["pressure"])
        df["flow_stability_flag"] = (df["flow_variance"] < 0.5).astype(int)

        # Anomaly-derived features (if anomaly_flag exists from previous model stage)
        if "anomaly_flag" in df.columns:
            df["anomaly_count_rolling"] = df["anomaly_flag"].rolling(window=10).sum().fillna(0)
            
            # Simple time-since-last-anomaly counter
            # In a real rolling buffer, this would be more complex, 
            # here we use a cumulative approach within the current block.
            df["time_since_last_anomaly"] = (df["anomaly_flag"] == 0).cumsum() - \
                                            (df["anomaly_flag"] == 0).cumsum().where(df["anomaly_flag"] == 1).ffill().fillna(0)
        else:
            df["anomaly_flag"] = 0
            df["anomaly_count_rolling"] = 0
            df["time_since_last_anomaly"] = 0

        # ── Ensure all columns exist ────────────────────────
        for col in self.feature_columns:
            if col not in df.columns:
                df[col] = 0

        return df[self.feature_columns]


class FeatureBuffer:
    """Maintains a rolling history window for real-time inference."""

    def __init__(self, size=10):
        self.buffer = deque(maxlen=size)
        self.pipeline = FeaturePipeline()

    def update(self, new_row_dict: dict) -> pd.DataFrame:
        """Updates history and returns the latest transformed feature vector."""
        self.buffer.append(new_row_dict)

        # Convert buffer to DataFrame for pipeline processing
        df = pd.DataFrame(list(self.buffer))

        # Transform the full buffer to get accurate rolling metrics
        transformed_df = self.pipeline.transform(df)

        # Return only the last row (current state)
        return transformed_df.iloc[-1:]
