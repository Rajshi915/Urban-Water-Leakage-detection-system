"""
LEGACY FALLBACK - Not used in the real-time pipeline.
This loader reads the DiTEC-WDN dataset from a local CSV file.
The active pipeline collects real-time data via the /predict API endpoint.
"""

import pandas as pd

def load_ditec_dataset(filepath="data/pressure_data.csv"):
    """
    Loads the real DiTEC-WDN Dataset.
    This dataset contains realistic hydraulic network scenarios:
    - pressure
    - flow
    - demand
    - leak states
    
    Use this helper to train your anomaly model using realistic pressure behavior.
    """
    try:
        df = pd.read_csv(filepath)
        print(f"Successfully loaded {len(df)} records from {filepath}.")
        return df
    except FileNotFoundError:
        print(f"Dataset not found at {filepath}. Please download the DiTEC-WDN dataset and place it there.")
        return None

if __name__ == "__main__":
    df = load_ditec_dataset()
    if df is not None:
        print(df.head())
