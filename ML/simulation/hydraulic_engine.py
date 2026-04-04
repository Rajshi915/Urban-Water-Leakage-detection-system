"""
Hydraulic Simulation Engine
Runs WNTR hydraulic simulations and extracts pressure/flow data.
"""

import pandas as pd
import numpy as np

try:
    import wntr
except ImportError:
    wntr = None
    print("Warning: wntr not installed. Run: pip install wntr")


def run_simulation(wn, duration_hrs: int = None) -> dict:
    """
    Runs a hydraulic simulation on the given water network model.
    
    Returns dict with:
    - pressures: DataFrame (timestep x nodes)
    - flowrates: DataFrame (timestep x links)
    - demands:   DataFrame (timestep x nodes)
    - metadata:  simulation info
    """
    if wntr is None:
        raise ImportError("wntr is required. Install with: pip install wntr")

    if duration_hrs:
        wn.options.time.duration = duration_hrs * 3600

    # Run simulation using WNTR's built-in simulator
    sim = wntr.sim.WNTRSimulator(wn)
    results = sim.run_sim()

    # Extract data
    pressures = results.node["pressure"]
    flowrates = results.link["flowrate"]
    demands = results.node["demand"]

    metadata = {
        "duration_hrs": wn.options.time.duration / 3600,
        "timestep_sec": wn.options.time.hydraulic_timestep,
        "num_timesteps": len(pressures),
        "num_nodes": pressures.shape[1],
        "num_links": flowrates.shape[1],
    }

    return {
        "pressures": pressures,
        "flowrates": flowrates,
        "demands": demands,
        "metadata": metadata,
    }


def extract_node_timeseries(results: dict, node_id: str) -> pd.Series:
    """Extract pressure time series for a specific node."""
    return results["pressures"][node_id]


def extract_link_timeseries(results: dict, link_id: str) -> pd.Series:
    """Extract flow rate time series for a specific link."""
    return results["flowrates"][link_id]


def compute_pressure_residuals(
    normal_results: dict,
    current_results: dict,
) -> pd.DataFrame:
    """
    Computes pressure residuals between normal and current conditions.
    Large residuals indicate possible leaks.
    
    residual = |pressure_current - pressure_normal|
    """
    residuals = (
        current_results["pressures"] - normal_results["pressures"]
    ).abs()
    return residuals


def get_simulation_summary(results: dict) -> dict:
    """Returns a JSON-serializable summary of simulation results."""
    pressures = results["pressures"]
    flowrates = results["flowrates"]

    return {
        "metadata": results["metadata"],
        "pressure_stats": {
            "mean": float(pressures.values.mean()),
            "min": float(pressures.values.min()),
            "max": float(pressures.values.max()),
            "std": float(pressures.values.std()),
        },
        "flow_stats": {
            "mean": float(flowrates.values.mean()),
            "min": float(flowrates.values.min()),
            "max": float(flowrates.values.max()),
            "std": float(flowrates.values.std()),
        },
        "node_avg_pressures": {
            col: round(float(pressures[col].mean()), 2)
            for col in list(pressures.columns)[:10]  # first 10 for brevity
        },
    }


if __name__ == "__main__":
    from network.graph_builder import create_sample_network

    wn = create_sample_network()
    results = run_simulation(wn)
    summary = get_simulation_summary(results)
    print(f"Simulation complete: {summary['metadata']}")
    print(f"Pressure range: {summary['pressure_stats']['min']:.1f} - {summary['pressure_stats']['max']:.1f} m")
