

import requests
import time
import random
import math
from datetime import datetime

API_URL = "http://localhost:8000/predict/ensemble"

# Scenario weights (approximate — Normal is most common)
SCENARIOS = {
    "normal": 0.70,
    "leak": 0.15,
    "theft": 0.10,
    "contamination": 0.05,
}


from typing import Optional

def generate_sensor_data(scenario: Optional[str] = None):
    
    
   
    if scenario is None:
        scenario = random.choices(
            list(SCENARIOS.keys()),
            weights=list(SCENARIOS.values()),
            k=1
        )[0]
    
    
    hour = datetime.now().hour + datetime.now().minute / 60.0
    diurnal = (
        1.0
        + 0.3 * math.exp(-0.5 * ((hour - 8) / 1.5) ** 2)
        + 0.25 * math.exp(-0.5 * ((hour - 19) / 1.5) ** 2)
        - 0.2 * math.exp(-0.5 * ((hour - 3) / 2.0) ** 2)
    )
    
    
    base_flow = 35.0 * diurnal + random.uniform(-2, 2)
    base_pressure = 45.0 - (diurnal - 1) * 5 + random.uniform(-1, 1)
    
    if scenario == "normal":
        flow = base_flow + random.uniform(-3, 3)
        pressure = base_pressure + random.uniform(-2, 2)
        ph = random.uniform(6.8, 7.5)
        turbidity = random.uniform(0.8, 2.5)
        dissolved_oxygen = random.uniform(7.0, 9.0)
    
    elif scenario == "leak":
        flow = base_flow + random.uniform(15, 50)        # Flow increases
        pressure = base_pressure - random.uniform(15, 30) # Pressure drops
        ph = random.uniform(6.7, 7.4)
        turbidity = random.uniform(2.0, 6.0)              # Slight turbidity increase
        dissolved_oxygen = random.uniform(6.0, 8.0)
    
    elif scenario == "theft":
        flow = base_flow - random.uniform(12, 25)         # Flow drops suddenly
        pressure = base_pressure + random.uniform(-3, 3)  # Pressure mostly stable
        ph = random.uniform(6.8, 7.3)
        turbidity = random.uniform(0.8, 2.0)
        dissolved_oxygen = random.uniform(7.0, 9.0)
    
    elif scenario == "contamination":
        flow = base_flow + random.uniform(-3, 5)
        pressure = base_pressure + random.uniform(-3, 3)
        # pH goes out of range
        if random.random() < 0.5:
            ph = random.uniform(5.0, 6.3)   # Too acidic
        else:
            ph = random.uniform(8.7, 9.8)   # Too alkaline
        turbidity = random.uniform(8.0, 25.0)  # High turbidity
        dissolved_oxygen = random.uniform(2.0, 5.0)  # Low DO
    
    return {
        "flow": float(f"{max(0.0, float(flow)):.3f}"),
        "pressure": float(f"{max(0.0, float(pressure)):.2f}"),
        "ph": float(f"{float(ph):.2f}"),
        "turbidity": float(f"{float(turbidity):.2f}"),
        "dissolved_oxygen": float(f"{float(dissolved_oxygen):.2f}"),
        "lat": 23.2599,
        "lon": 77.4126,
        "_scenario": scenario,  
    }


def run_generator(interval=5):
    """Runs the live data generator, sending readings to the API."""
    print(f"🚀 AquaVision Live Data Generator (Realistic)")
    print(f"📡 Target: {API_URL}")
    print(f"⏱️  Interval: {interval}s")
    print(f"📊 Scenarios: {SCENARIOS}")
    print("-" * 60)
    
    stats = {"normal": 0, "leak": 0, "theft": 0, "contamination": 0, "errors": 0}
    
    try:
        while True:
            data = generate_sensor_data()
            scenario = data.pop("_scenario")
            
            try:
                response = requests.post(API_URL, json=data, timeout=10)
                if response.status_code == 200:
                    result = response.json()
                    pred = result.get("prediction", {})
                    verification = result.get("verification", {})
                    
                    is_anomaly = pred.get("anomaly", False)
                    verdict = verification.get("verdict", "UNKNOWN")
                    confidence = pred.get("confidence", 0)
                    
                   
                    icons = {
                        "normal": "✅", "leak": "🔴",
                        "theft": "🟡", "contamination": "🟣"
                    }
                    icon = icons.get(str(scenario), "❓")
                    
                    status = "⚠️  ANOMALY" if is_anomaly else "✅ NORMAL"
                    
                    print(
                        f"[{datetime.now().strftime('%H:%M:%S')}] "
                        f"{icon} {str(scenario):>13s} | "
                        f"Flow: {data['flow']:>6.1f} | "
                        f"Press: {data['pressure']:>5.1f} | "
                        f"pH: {float(data['ph']):.1f} | "
                        f"Turb: {float(data['turbidity']):>5.1f} | "
                        f"{status} | "
                        f"Verdict: {verdict} ({confidence:.2f})"
                    )
                    stats[str(scenario)] += 1
                else:
                    print(f"   Error: Server returned {response.status_code}")
                    stats["errors"] += 1
                    
            except requests.exceptions.ConnectionError:
                print("❌ Cannot connect to API. Is it running? (python -m uvicorn api.main:app)")
                stats["errors"] += 1
            except Exception as e:
                print(f"❌ Error: {e}")
                stats["errors"] += 1
            
            time.sleep(interval)
            
    except KeyboardInterrupt:
        print(f"\n{'─' * 60}")
        print("Generator stopped. Stats:")
        for k, v in stats.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    import sys
    interval = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    run_generator(interval)
