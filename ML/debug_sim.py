import wntr
from network.graph_builder import create_sample_network

try:
    print("Building network...")
    wn = create_sample_network()
    print(f"Network: {wn.num_junctions} junctions, {wn.num_pipes} pipes")
    
    print("Running simulation...")
    sim = wntr.sim.WNTRSimulator(wn)
    results = sim.run_sim()
    
    pressures = results.node["pressure"]
    print(f"Simulation complete. Results shape: {pressures.shape}")
    print(f"Columns: {list(pressures.columns)}")
    print(f"Index: {list(pressures.index)}")
    
    if pressures.empty:
        print("Error: Simulation results are empty!")
    else:
        print("Success: Simulation produced data.")

except Exception as e:
    print(f"Caught exception: {e}")
    import traceback
    traceback.print_exc()
