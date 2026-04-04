"""
Scenario Manager
Manages the lifecycle of simulation scenarios:
create → simulate → extract features → label → save.
"""

import os
from typing import Optional
import pandas as pd
from config import PROCESSED_DATA_DIR, NUM_LEAK_SCENARIOS

try:
    from network.graph_builder import create_sample_network
    from simulation.leak_simulator import generate_leak_scenarios
except ImportError as e:
    print(f"Import warning: {e}")


SCENARIO_DATA_PATH = os.path.join(PROCESSED_DATA_DIR, "scenario_training_data.csv")


def run_full_pipeline(n_scenarios: Optional[int] = None, save: bool = True) -> pd.DataFrame:
    """
    Full scenario pipeline:
    1. Build sample water network
    2. Generate leak/no-leak scenarios via hydraulic simulation
    3. Save labeled dataset for ML training
    
    Returns the generated DataFrame.
    """
    n = n_scenarios or NUM_LEAK_SCENARIOS

    print("=" * 60)
    print("AquaVision Scenario Pipeline")
    print("=" * 60)

    # Step 1: Build network
    print("\n[1/3] Building water network...")
    wn = create_sample_network()
    print(f"  Network: {wn.num_junctions} junctions, {wn.num_pipes} pipes")

    # Step 2: Generate scenarios
    print(f"\n[2/3] Generating {n} scenarios (leak + normal)...")
    df = generate_leak_scenarios(wn, n_scenarios=n)

    # Step 3: Save
    if df.empty:
        print("\n[!] WARNING: No data generated. Simulation might have failed.")
        return df

    if save:
        os.makedirs(os.path.dirname(SCENARIO_DATA_PATH), exist_ok=True)
        df.to_csv(SCENARIO_DATA_PATH, index=False)
        print(f"\n[3/3] Saved {len(df)} samples to {SCENARIO_DATA_PATH}")

    print("\n" + "=" * 60)
    print(f"Pipeline complete: {len(df)} samples")
    if not df.empty and 'leak_active' in df.columns:
        print(f"  Normal: {int((df['leak_active'] == 0).sum())}")
        print(f"  Leak:   {int((df['leak_active'] == 1).sum())}")
    print("=" * 60)

    return df


def load_scenario_data() -> pd.DataFrame:
    """Loads previously generated scenario training data."""
    if not os.path.exists(SCENARIO_DATA_PATH):
        print(f"No scenario data found at {SCENARIO_DATA_PATH}")
        print("Run: python -m simulation.scenario_manager")
        return None

    df = pd.read_csv(SCENARIO_DATA_PATH)
    print(f"Loaded {len(df)} scenario samples")
    return df


def get_scenario_summary() -> dict:
    """Returns summary of available scenario data."""
    df = load_scenario_data()
    if df is None:
        return {"status": "no_data", "count": 0}

    return {
        "status": "ready",
        "count": len(df),
        "normal_samples": int((df["leak_active"] == 0).sum()),
        "leak_samples": int((df["leak_active"] == 1).sum()),
        "unique_scenarios": df["scenario"].nunique(),
        "columns": list(df.columns),
    }


if __name__ == "__main__":
    run_full_pipeline(n_scenarios=10)
