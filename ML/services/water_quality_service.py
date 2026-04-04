"""
Water Quality Data Service
Provides pH, turbidity, dissolved oxygen and other quality metrics
"""

import random
import os


WATER_QUALITY_FILE = "data/raw/water_quality_data.csv"


def get_water_quality_data(lat: float = 23.2599, lon: float = 77.4126) -> dict:
    """
    Returns water quality parameters for a given location.
    Uses cached data or generates realistic fallback values.
    """
    if os.path.exists(WATER_QUALITY_FILE):
        import pandas as pd
        df = pd.read_csv(WATER_QUALITY_FILE)
        row = df.iloc[0]
        return {
            "ph": float(row.get("ph", 7.0)),
            "turbidity": float(row.get("turbidity_ntu", 1.0)),
            "dissolved_oxygen": float(row.get("dissolved_oxygen_mgl", 8.0)),
            "conductivity": float(row.get("conductivity_uscm", 500)),
            "chloride": float(row.get("chloride_mgl", 50)),
            "nitrate": float(row.get("nitrate_mgl", 5)),
        }

    return {
        "ph": random.uniform(6.5, 8.5),
        "turbidity": random.uniform(0.5, 5.0),
        "dissolved_oxygen": random.uniform(6.0, 10.0),
        "conductivity": random.uniform(200, 800),
        "chloride": random.uniform(20, 100),
        "nitrate": random.uniform(1, 10),
    }


def generate_water_quality_training_data(n_samples: int = 1000) -> dict:
    """Generates synthetic water quality data for training."""
    import pandas as pd

    data = []
    for _ in range(n_samples):
        is_contaminated = random.random() < 0.1

        if is_contaminated:
            data.append({
                "lat": 23.25 + random.uniform(-0.1, 0.1),
                "lon": 77.41 + random.uniform(-0.1, 0.1),
                "timestamp": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                "ph": random.uniform(5.5, 6.5),
                "turbidity_ntu": random.uniform(10.0, 50.0),
                "dissolved_oxygen_mgl": random.uniform(2.0, 5.0),
                "conductivity_uscm": random.uniform(800, 2000),
                "chloride_mgl": random.uniform(100, 300),
                "nitrate_mgl": random.uniform(20, 50),
                "label": 3,
            })
        else:
            data.append({
                "lat": 23.25 + random.uniform(-0.1, 0.1),
                "lon": 77.41 + random.uniform(-0.1, 0.1),
                "timestamp": f"2024-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
                "ph": random.uniform(6.8, 7.8),
                "turbidity_ntu": random.uniform(0.5, 3.0),
                "dissolved_oxygen_mgl": random.uniform(7.0, 10.0),
                "conductivity_uscm": random.uniform(200, 600),
                "chloride_mgl": random.uniform(20, 80),
                "nitrate_mgl": random.uniform(1, 8),
                "label": 0,
            })

    os.makedirs("data/raw", exist_ok=True)
    df = pd.DataFrame(data)
    df.to_csv(WATER_QUALITY_FILE, index=False)
    print(f"Generated {n_samples} water quality records to {WATER_QUALITY_FILE}")

    return {"status": "generated", "count": n_samples}


if __name__ == "__main__":
    wq = get_water_quality_data()
    print("Water quality:", wq)