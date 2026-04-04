"""
LEGACY FALLBACK - Not used in the real-time pipeline.
This simulator generates fake SCADA data for testing purposes only.
The active pipeline uses real-time sensor data via the /predict API endpoint.
To use this as a fallback, run: python simulator/scada_simulator.py
"""

import random
import pandas as pd
import time
import os

def generate_sensor_data():

    flow = random.uniform(30,40)
    pressure = random.uniform(40,50)
    ph = random.uniform(6.8,7.2)
    turbidity = random.uniform(1,2)
    soil_moisture = random.uniform(-20, -8)

    # simulate leak sometimes
    if random.random() < 0.05:
        flow = random.uniform(70,100)
        pressure = random.uniform(5,20)

    return {
        "flow":flow,
        "pressure":pressure,
        "ph":ph,
        "turbidity":turbidity,
        "soil_moisture":soil_moisture
    }

data=[]

for i in range(5000):
    data.append(generate_sensor_data())

df = pd.DataFrame(data)

os.makedirs("data/raw", exist_ok=True)
df.to_csv("data/raw/scada_data.csv", index=False)

print("Dataset generated")