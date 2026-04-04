import wntr
from network.graph_builder import create_sample_network
from simulation.leak_simulator import generate_leak_scenarios
import pandas as pd

try:
    print("Building network...")
    wn = create_sample_network()
    
    print("Generating scenarios (n_scenarios=2)...")
    df = generate_leak_scenarios(wn, n_scenarios=2)
    
    print("Resulting DataFrame:")
    print(df.head())
    print(f"Shape: {df.shape}")
    
    if df.empty:
        print("Final result is EMPTY.")
    else:
        print("Final result is VALID.")

except Exception as e:
    print(f"Global exception: {e}")
    import traceback
    traceback.print_exc()
