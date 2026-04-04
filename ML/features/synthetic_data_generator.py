"""
Time-Series Coherent Synthetic Data Generator for AquaVision
Generates realistic training data as continuous time-series with:
- Diurnal flow/pressure patterns (higher morning/evening)
- Contiguous anomaly event windows (not random independent samples)
- Gradual onset for leaks (pressure drops over minutes)
- Correlated sensor noise
- Proper class distribution: 70% Normal, 15% Leak, 10% Theft, 5% Contamination
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random


OUTPUT_FILE = "data/processed/synthetic_training_data.csv"

LABEL_NAMES = {
    0: "Normal",
    1: "Leak",
    2: "Theft",
    3: "Contamination"
}


def generate_synthetic_data(n_samples: int = 10000, seed: int = 42) -> pd.DataFrame:
    """
    Generates synthetic training data as a coherent time-series.
    Anomaly events are injected as contiguous windows within normal operation.
    """
    np.random.seed(seed)
    random.seed(seed)

    # ── Base timeline ──────────────────────────────────────
    start_time = datetime(2026, 1, 1, 0, 0, 0)
    timestamps = [start_time + timedelta(minutes=i) for i in range(n_samples)]

    # ── Plan anomaly event windows ─────────────────────────
    # Target distribution: 70% Normal, 15% Leak, 10% Theft, 5% Contamination
    target_leak = int(n_samples * 0.15)
    target_theft = int(n_samples * 0.10)
    target_contam = int(n_samples * 0.05)

    labels = np.zeros(n_samples, dtype=int)  # 0 = Normal

    # Inject events as contiguous windows (realistic: events last 20–120 minutes)
    labels = _inject_event_windows(labels, 1, target_leak, min_len=20, max_len=120)
    labels = _inject_event_windows(labels, 2, target_theft, min_len=15, max_len=90)
    labels = _inject_event_windows(labels, 3, target_contam, min_len=10, max_len=60)

    # ── Generate sensor readings ───────────────────────────
    data = []
    # State variables for temporal coherence
    prev_flow = 35.0
    prev_pressure = 45.0
    prev_ph = 7.0
    prev_turbidity = 1.5
    prev_do = 8.0
    prev_soil_moisture = -15.0

    # Weather state (changes slowly)
    base_temp = 25.0
    base_humidity = 55.0
    rain_state = 0.0  # current rain intensity
    rain_accumulator_24h = []

    for i in range(n_samples):
        t = timestamps[i]
        label = labels[i]
        hour = t.hour + t.minute / 60.0

        # ── Diurnal pattern (flow peaks at 7-9 AM and 6-8 PM) ──
        diurnal_factor = (
            1.0
            + 0.3 * np.exp(-0.5 * ((hour - 8) / 1.5) ** 2)   # morning peak
            + 0.25 * np.exp(-0.5 * ((hour - 19) / 1.5) ** 2)  # evening peak
            - 0.2 * np.exp(-0.5 * ((hour - 3) / 2.0) ** 2)    # night dip
        )

        # ── Weather evolution (slow random walk) ──
        base_temp += np.random.normal(0, 0.05)
        base_temp = np.clip(base_temp, 15, 40)
        base_humidity += np.random.normal(0, 0.3)
        base_humidity = np.clip(base_humidity, 30, 90)

        # Rain: episodes that start/stop randomly
        if rain_state == 0 and np.random.random() < 0.002:
            rain_state = np.random.uniform(1, 15)  # start raining
        elif rain_state > 0:
            rain_state *= np.random.uniform(0.85, 1.05)
            if np.random.random() < 0.05:
                rain_state = 0  # stop raining

        rain_1h = max(0, rain_state + np.random.normal(0, 0.3))
        rain_accumulator_24h.append(rain_1h)
        if len(rain_accumulator_24h) > 1440:  # 24h at 1-min intervals
            rain_accumulator_24h.pop(0)
        rain_24h = sum(rain_accumulator_24h) / 60.0  # convert to mm

        # ── Soil moisture (affected by rain, slow decay) ──
        if rain_state > 0:
            prev_soil_moisture += rain_state * 0.02
        else:
            prev_soil_moisture -= 0.01  # slow drying
        prev_soil_moisture = np.clip(prev_soil_moisture, -25, 5)
        soil_moisture = prev_soil_moisture + np.random.normal(0, 0.2)

        # ── Base sensor values with correlated noise ──
        noise_common = np.random.normal(0, 0.5)  # correlated noise
        target_flow = 35.0 * diurnal_factor + noise_common
        target_pressure = 45.0 - (diurnal_factor - 1) * 5 + noise_common * 0.3

        # Smooth transitions (temporal coherence)
        alpha = 0.15  # smoothing factor
        flow = prev_flow + alpha * (target_flow - prev_flow) + np.random.normal(0, 0.3)
        pressure = prev_pressure + alpha * (target_pressure - prev_pressure) + np.random.normal(0, 0.2)
        ph = prev_ph + np.random.normal(0, 0.02)
        ph = np.clip(ph, 6.5, 8.5)
        turbidity = prev_turbidity + np.random.normal(0, 0.05)
        turbidity = max(0.5, turbidity)
        do_val = prev_do + np.random.normal(0, 0.05)
        do_val = np.clip(do_val, 5, 10)

        # ── Apply anomaly patterns ──
        if label == 1:  # Leak
            # Gradual onset: compute how far into the event window we are
            window_progress = _get_event_progress(labels, i, 1)
            leak_severity = min(1.0, window_progress * 2)  # ramps up over first half

            pressure -= leak_severity * np.random.uniform(15, 30)
            flow += leak_severity * np.random.uniform(10, 40)
            turbidity += leak_severity * np.random.uniform(0.5, 3)
            soil_moisture += leak_severity * np.random.uniform(3, 10)
            soil_moisture = min(soil_moisture, 5)

        elif label == 2:  # Theft
            # Sudden flow drop, pressure mostly unchanged
            flow -= np.random.uniform(12, 25)
            pressure += np.random.normal(0, 2)  # slight pressure change
            # Theft happens in dry conditions typically
            soil_moisture = min(soil_moisture, -10)

        elif label == 3:  # Contamination
            # pH goes out of range, turbidity spikes
            if np.random.random() < 0.5:
                ph = np.random.uniform(5.0, 6.3)
            else:
                ph = np.random.uniform(8.7, 9.8)
            turbidity += np.random.uniform(5, 20)
            do_val -= np.random.uniform(2, 4)
            do_val = max(1.5, do_val)

        # ── Pipeline metadata (constant per sensor, varies slightly) ──
        sensor_idx = (i // 500) % 20  # rotate through 20 sensors
        np.random.seed(seed + sensor_idx + 1000)
        pipeline_age = np.random.randint(5, 35)
        material = ["CI", "DI", "PVC", "HDPE"][sensor_idx % 4]
        diameter = [100, 150, 200, 250][sensor_idx % 4]
        pop_density = 200 + sensor_idx * 90
        np.random.seed(seed + i)  # restore per-timestep seed

        ndvi = 0.3 + 0.1 * np.sin(2 * np.pi * i / 720) + np.random.normal(0, 0.02)
        ndvi = np.clip(ndvi, 0.05, 0.85)

        record = {
            "timestamp": t.isoformat(),
            "sensor_id": f"S{sensor_idx + 1:03d}",
            "lat": round(23.25 + np.sin(sensor_idx) * 0.05, 6),
            "lon": round(77.41 + np.cos(sensor_idx) * 0.05, 6),
            "flow": round(max(0, flow), 2),
            "pressure": round(max(0, pressure), 2),
            "ph": round(np.clip(ph, 4.0, 10.0), 2),
            "turbidity": round(max(0.1, turbidity), 2),
            "dissolved_oxygen": round(max(0, do_val), 2),
            "temperature": round(base_temp + np.random.normal(0, 0.3), 1),
            "humidity": round(base_humidity + np.random.normal(0, 1), 1),
            "rain_last_hour": round(max(0, rain_1h), 1),
            "rain_24h": round(max(0, rain_24h), 1),
            "soil_moisture": round(np.clip(soil_moisture, -25, 5), 2),
            "ndvi": round(ndvi, 3),
            "vegetation_index": round(ndvi, 3),
            "elevation": 100 + sensor_idx * 3,
            "pipeline_age": pipeline_age,
            "pipe_material": material,
            "pipe_diameter": diameter,
            "population_density": pop_density,
            "label": int(label)
        }
        data.append(record)

        # Update state for next timestep
        prev_flow = flow
        prev_pressure = pressure
        prev_ph = ph
        prev_turbidity = min(turbidity, 5) if label == 0 else turbidity
        prev_do = do_val

    df = pd.DataFrame(data)

    os.makedirs("data/processed", exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print(f"Generated {len(df)} time-series synthetic records to {OUTPUT_FILE}")
    print(f"Distribution: {df['label'].value_counts().sort_index().to_dict()}")
    print(f"Time range: {df['timestamp'].iloc[0]} - {df['timestamp'].iloc[-1]}")

    return df


def _inject_event_windows(labels: np.ndarray, event_type: int, target_count: int,
                           min_len: int = 15, max_len: int = 100) -> np.ndarray:
    """Injects contiguous event windows into the label array, avoiding overlaps."""
    n = len(labels)
    injected = 0
    attempts = 0
    max_attempts = 500

    while injected < target_count and attempts < max_attempts:
        window_len = min(random.randint(min_len, max_len), target_count - injected)
        # Dynamic margin based on dataset size
        margin = min(100, n // 10)
        start_max = n - window_len - margin
        start = random.randint(margin, max(margin, start_max))

        # Check for overlap with existing events
        if np.all(labels[start:start + window_len] == 0):
            labels[start:start + window_len] = event_type
            injected += window_len
        attempts += 1

    return labels


def _get_event_progress(labels: np.ndarray, idx: int, event_type: int) -> float:
    """Returns 0.0-1.0 indicating how far into an event window we are."""
    # Find the start of the current event window
    start = idx
    while start > 0 and labels[start - 1] == event_type:
        start -= 1

    # Find the end
    end = idx
    while end < len(labels) - 1 and labels[end + 1] == event_type:
        end += 1

    window_len = end - start + 1
    if window_len <= 1:
        return 1.0
    return (idx - start) / window_len


def add_noise_and_variation(df: pd.DataFrame, noise_level: float = 0.05) -> pd.DataFrame:
    """Adds realistic noise to make the model more robust."""
    numeric_cols = ["flow", "pressure", "ph", "turbidity", "temperature", "humidity"]

    for col in numeric_cols:
        if col in df.columns:
            noise = np.random.normal(0, noise_level * df[col].std(), len(df))
            df[col] = df[col] + noise

    return df


if __name__ == "__main__":
    df = generate_synthetic_data(n_samples=10000)
    print("\nSynthetic data generation complete!")
    print(df["label"].value_counts().sort_index())
    print(f"\nSample rows:\n{df.head()}")
