"""
Leak Simulator
Injects leaks into the water network model and generates labeled training data.
Uses WNTR's built-in leak modeling capabilities.
"""

import random
import pandas as pd
import numpy as np

try:
    import wntr
except ImportError:
    wntr = None


def _write_inpfile(wn, path: str):
    """Write a WNTR network to INP with version-compatible API."""
    if hasattr(wn, "write_inpfile"):
        wn.write_inpfile(path)
        return
    if wntr is not None and hasattr(wntr.network, "io") and hasattr(wntr.network.io, "write_inpfile"):
        wntr.network.io.write_inpfile(wn, path)
        return
    raise AttributeError("No compatible write_inpfile method found")


def inject_leak(wn, junction_id: str, leak_area: float = 0.01, start_time: int = 7200):
    """
    Injects a leak at a specific junction node.
    
    Args:
        wn: WNTR WaterNetworkModel
        junction_id: Node where leak occurs
        leak_area: Leak orifice area in m^2 (0.001 = small, 0.05 = large)
        start_time: Leak start time in seconds from simulation start
    
    Returns:
        Modified WaterNetworkModel (copy)
    """
    if wntr is None:
        raise ImportError("wntr is required")

    wn_leak = wntr.network.WaterNetworkModel()

    # Deep copy by writing and reading INP
    import tempfile, os
    tmpfile = os.path.join(tempfile.gettempdir(), "aquavision_temp.inp")
    _write_inpfile(wn, tmpfile)
    wn_leak = wntr.network.WaterNetworkModel(tmpfile)
    os.remove(tmpfile)

    # Add leak to the junction
    node = wn_leak.get_node(junction_id)
    node.add_leak(wn_leak, area=leak_area, start_time=start_time)

    return wn_leak


def generate_leak_scenarios(wn, n_scenarios: int = 20, seed: int = 42) -> pd.DataFrame:
    """
    Generates labeled training data by simulating multiple leak and no-leak scenarios.
    
    For each scenario:
    1. Randomly picks a junction for the leak
    2. Randomly picks a leak size
    3. Runs hydraulic simulation
    4. Extracts pressure/flow features at each timestep
    5. Labels each timestep as leak/no-leak
    
    Returns a DataFrame with columns:
    - timestep, junction pressures, pipe flows, leak_active, leak_node, leak_area
    """
    if wntr is None:
        raise ImportError("wntr is required")

    random.seed(seed)
    np.random.seed(seed)

    # Get junction names
    junction_names = [name for name, _ in wn.junctions()]

    all_data = []

    # ─── Normal (no-leak) scenarios ─────────────────────
    n_normal = n_scenarios // 3  # 1/3 normal, 2/3 leak
    print(f"Generating {n_normal} normal scenarios...")

    for i in range(n_normal):
        try:
            print(f"  Starting normal scenario {i+1}/{n_normal}...")
            # Add slight demand variation for realism
            wn_copy = _copy_network(wn)
            _vary_demands(wn_copy, factor=0.1)

            sim = wntr.sim.WNTRSimulator(wn_copy)
            results = sim.run_sim()
            print(f"  Simulation run successful for normal scenario {i+1}")

            pressures = results.node["pressure"]
            flowrates = results.link["flowrate"]
            print(f"  Extracted {len(pressures)} timesteps")

            for t_idx, t in enumerate(pressures.index):
                row = {"timestep": t_idx, "scenario": f"normal_{i}"}

                # Node pressures
                for col in pressures.columns:
                    if col.startswith("J"):
                        row[f"pressure_{col}"] = pressures.loc[t, col]

                # Mean flow
                row["mean_flow"] = flowrates.loc[t].mean()
                row["max_pressure_drop"] = pressures.loc[t].diff().abs().max() if t_idx > 0 else 0

                row["leak_active"] = 0
                row["leak_node"] = "none"
                row["leak_area"] = float(0.0)

                all_data.append(row)

            print(f"  Normal scenario {i + 1}/{n_normal} complete")
        except Exception as e:
            print(f"  Normal scenario {i} failed: {e}")
            import traceback
            traceback.print_exc()

    # ─── Leak scenarios ─────────────────────────────────
    n_leak = n_scenarios - n_normal
    print(f"Generating {n_leak} leak scenarios...")

    for i in range(n_leak):
        try:
            leak_node = random.choice(junction_names)
            leak_area = random.uniform(0.001, 0.05)
            leak_start = random.randint(3600, 12 * 3600)  # 1-12 hours in

            print(f"  Starting leak scenario {i+1}/{n_leak} at {leak_node}...")
            wn_leak = inject_leak(wn, leak_node, leak_area, leak_start)
            _vary_demands(wn_leak, factor=0.1)

            sim = wntr.sim.WNTRSimulator(wn_leak)
            results = sim.run_sim()
            print(f"  Simulation run successful for leak scenario {i+1}")

            pressures = results.node["pressure"]
            flowrates = results.link["flowrate"]
            print(f"  Extracted {len(pressures)} timesteps")

            for t_idx, t in enumerate(pressures.index):
                row = {"timestep": t_idx, "scenario": f"leak_{i}"}

                for col in pressures.columns:
                    if col.startswith("J"):
                        row[f"pressure_{col}"] = pressures.loc[t, col]

                row["mean_flow"] = flowrates.loc[t].mean()
                row["max_pressure_drop"] = 0

                is_leak_active = (t >= leak_start)
                row["leak_active"] = 1 if is_leak_active else 0
                row["leak_node"] = leak_node if is_leak_active else "none"
                row["leak_area"] = float(leak_area) if is_leak_active else float(0.0)

                all_data.append(row)

            print(f"  Leak scenario {i + 1}/{n_leak} complete")
        except Exception as e:
            print(f"  Leak scenario {i} failed: {e}")
            import traceback
            traceback.print_exc()

    if not all_data:
        print("Error: No data was generated in any scenario!")
        return pd.DataFrame()

    df = pd.DataFrame(all_data)
    leak_count = df['leak_active'].sum() if 'leak_active' in df.columns else 0
    print(f"\nGenerated {len(df)} total training samples ({leak_count} with active leaks)")
    return df


def _copy_network(wn):
    """Creates a deep copy of the water network model."""
    import tempfile, os
    tmpfile = os.path.join(tempfile.gettempdir(), "aquavision_copy.inp")
    _write_inpfile(wn, tmpfile)
    wn_copy = wntr.network.WaterNetworkModel(tmpfile)
    os.remove(tmpfile)
    return wn_copy


def _vary_demands(wn, factor: float = 0.1):
    """Adds random demand variation for realistic scenarios."""
    for _, junction in wn.junctions():
        try:
            base_value = junction.demand_timeseries_list[0].base_value
        except Exception:
            base_value = getattr(junction, "base_demand", 0)

        if base_value and base_value > 0:
            variation = random.uniform(-float(factor), float(factor))
            try:
                junction.demand_timeseries_list[0].base_value = base_value * (1.0 + variation)
            except Exception:
                pass


if __name__ == "__main__":
    from network.graph_builder import create_sample_network

    wn = create_sample_network()
    df = generate_leak_scenarios(wn, n_scenarios=6)
    print(f"\nDataset shape: {df.shape}")
    print(f"Columns: {list(df.columns)[:10]}...")
    print(f"Leak ratio: {df['leak_active'].mean():.2%}")
