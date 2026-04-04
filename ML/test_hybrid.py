import pandas as pd
from model.hybrid_model import HybridModel

try:
    h = HybridModel()
    h.load()
    default_data = {
        "flow": 120.0,
        "pressure": 15.5,
        "ph": 7.2,
        "turbidity": 1.5,
        "dissolved_oxygen": 8.0,
        "temperature": 25.0,
        "humidity": 60.0,
        "rain_last_hour": 0.0,
        "soil_moisture": -10.0,
        "ndvi": 0.6,
        "pipeline_age": 5.0,
        "pipe_diameter": 0.6,
        "population_density": 300.0,
        "pressure_diff": 0.0,
        "flow_diff": 0.0,
        "pressure_drop": 0.0
    }
    result = h.predict(default_data)
    print("Success:", result)
except Exception as e:
    import traceback
    traceback.print_exc()
