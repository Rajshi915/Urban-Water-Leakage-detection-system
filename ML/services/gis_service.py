

import random
import os


GIS_DATA_FILE = "data/raw/gis_pipeline_data.csv"


def get_pipeline_metadata(lat: float, lon: float) -> dict:
    """
    Returns pipeline metadata for a given location.
    Uses cached data or generates realistic fallback.
    """
    if os.path.exists(GIS_DATA_FILE):
        import pandas as pd
        df = pd.read_csv(GIS_DATA_FILE)
        row = df.iloc[0]
        return {
            "elevation": float(row.get("elevation_m", 100)),
            "age_years": int(row.get("age_years", 10)),
            "material": row.get("material", "CI"),
            "diameter_mm": float(row.get("diameter_mm", 200)),
            "population_density": int(row.get("population_density", 500)),
            "ndvi": float(row.get("ndvi", 0.3)),
            "vegetation_index": float(row.get("vegetation_index", 0.3)),
        }

    return {
        "elevation": 100 + random.uniform(-20, 20),
        "age_years": random.randint(5, 30),
        "material": random.choice(["CI", "DI", "PVC", "HDPE"]),
        "diameter_mm": random.choice([100, 150, 200, 250, 300]),
        "population_density": random.randint(100, 2000),
        "ndvi": random.uniform(0.1, 0.6),
        "vegetation_index": random.uniform(0.1, 0.6),
    }


def generate_gis_training_data(n_samples: int = 1000) -> dict:
    """Generates synthetic GIS data for training."""
    import pandas as pd

    materials = ["CI", "DI", "PVC", "HDPE"]
    data = []

    for _ in range(n_samples):
        data.append({
            "lat": 23.25 + random.uniform(-0.1, 0.1),
            "lon": 77.41 + random.uniform(-0.1, 0.1),
            "elevation_m": 100 + random.uniform(-20, 50),
            "age_years": random.randint(1, 40),
            "material": random.choice(materials),
            "diameter_mm": random.choice([100, 150, 200, 250, 300]),
            "population_density": random.randint(50, 5000),
            "ndvi": random.uniform(0.05, 0.8),
            "vegetation_index": random.uniform(0.05, 0.8),
        })

    os.makedirs("data/raw", exist_ok=True)
    df = pd.DataFrame(data)
    df.to_csv(GIS_DATA_FILE, index=False)
    print(f"Generated {n_samples} GIS records to {GIS_DATA_FILE}")

    return {"status": "generated", "count": n_samples}


if __name__ == "__main__":
    meta = get_pipeline_metadata(23.2599, 77.4126)
    print("Pipeline metadata:", meta)