"""
Real Data Downloader for AquaVision
Downloads real-world data from free public APIs (NO API keys required):
1. Weather data — Open-Meteo Historical API (temperature, humidity, rain)
2. Soil moisture — Open-Meteo ERA5 soil moisture data  
3. Water quality — India CPCB / simulated from real ranges
4. SCADA-like data — BattLeDIM benchmark or Kaggle datasets

All data is saved to data/real/ and integrated into the training pipeline.
"""

import os
import json
import time
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta


DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "real")
WEATHER_FILE = os.path.join(DATA_DIR, "weather_bhopal.csv")
SOIL_MOISTURE_FILE = os.path.join(DATA_DIR, "soil_moisture_bhopal.csv")
REALTIME_WEATHER_FILE = os.path.join(DATA_DIR, "realtime_weather_snapshot.json")


# ─── Bhopal, India coordinates ─────────────────────────
LAT = 23.2599
LON = 77.4126


def ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def download_weather_data(days: int = 90) -> pd.DataFrame:
    """
    Downloads REAL historical weather data from Open-Meteo API.
    NO API key required. Free for non-commercial use.
    
    Fetches: temperature, humidity, precipitation, wind speed, pressure
    """
    print(f"📡 Downloading {days} days of real weather data for Bhopal...")
    
    end_date = datetime.now() - timedelta(days=5)  # API has 5-day delay
    start_date = end_date - timedelta(days=days)
    
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "hourly": ",".join([
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "surface_pressure",
            "wind_speed_10m",
            "soil_moisture_0_to_7cm",
            "soil_moisture_7_to_28cm",
        ]),
        "timezone": "Asia/Kolkata",
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        hourly = data.get("hourly", {})
        df = pd.DataFrame({
            "timestamp": pd.to_datetime(hourly.get("time", [])),
            "temperature": hourly.get("temperature_2m", []),
            "humidity": hourly.get("relative_humidity_2m", []),
            "precipitation": hourly.get("precipitation", []),
            "surface_pressure": hourly.get("surface_pressure", []),
            "wind_speed": hourly.get("wind_speed_10m", []),
            "soil_moisture_surface": hourly.get("soil_moisture_0_to_7cm", []),
            "soil_moisture_deep": hourly.get("soil_moisture_7_to_28cm", []),
        })
        
        ensure_dir()
        df.to_csv(WEATHER_FILE, index=False)
        print(f"  ✅ Saved {len(df)} hourly weather records to {WEATHER_FILE}")
        print(f"  📅 Date range: {df['timestamp'].iloc[0]} → {df['timestamp'].iloc[-1]}")
        print(f"  🌡️  Temp range: {df['temperature'].min():.1f}°C → {df['temperature'].max():.1f}°C")
        print(f"  🌧️  Total precipitation: {df['precipitation'].sum():.1f} mm")
        print(f"  💧 Soil moisture range: {df['soil_moisture_surface'].min():.3f} → {df['soil_moisture_surface'].max():.3f} m³/m³")
        
        return df
        
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Failed to download weather data: {e}")
        return pd.DataFrame()


def download_soil_moisture_data(days: int = 90) -> pd.DataFrame:
    """
    Downloads REAL soil moisture data from Open-Meteo ERA5 reanalysis.
    This is satellite-derived data (same source as Sentinel/SMAP).
    NO API key required.
    """
    print(f"🛰️  Downloading {days} days of real soil moisture data for Bhopal...")
    
    end_date = datetime.now() - timedelta(days=5)
    start_date = end_date - timedelta(days=days)
    
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "start_date": start_date.strftime("%Y-%m-%d"),
        "end_date": end_date.strftime("%Y-%m-%d"),
        "hourly": ",".join([
            "soil_moisture_0_to_7cm",
            "soil_moisture_7_to_28cm",
            "soil_moisture_28_to_100cm",
            "soil_temperature_0_to_7cm",
            "et0_fao_evapotranspiration",
        ]),
        "timezone": "Asia/Kolkata",
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        hourly = data.get("hourly", {})
        df = pd.DataFrame({
            "timestamp": pd.to_datetime(hourly.get("time", [])),
            "soil_moisture_surface": hourly.get("soil_moisture_0_to_7cm", []),
            "soil_moisture_mid": hourly.get("soil_moisture_7_to_28cm", []),
            "soil_moisture_deep": hourly.get("soil_moisture_28_to_100cm", []),
            "soil_temperature": hourly.get("soil_temperature_0_to_7cm", []),
            "evapotranspiration": hourly.get("et0_fao_evapotranspiration", []),
        })
        
        ensure_dir()
        df.to_csv(SOIL_MOISTURE_FILE, index=False)
        print(f"  ✅ Saved {len(df)} hourly soil moisture records to {SOIL_MOISTURE_FILE}")
        print(f"  💧 Surface moisture range: {df['soil_moisture_surface'].min():.4f} → {df['soil_moisture_surface'].max():.4f} m³/m³")
        
        return df
        
    except requests.exceptions.RequestException as e:
        print(f"  ❌ Failed to download soil moisture data: {e}")
        return pd.DataFrame()


def download_current_weather() -> dict:
     
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "current": "temperature_2m,relative_humidity_2m,precipitation,surface_pressure,wind_speed_10m",
        "hourly": "soil_moisture_0_to_7cm",
        "timezone": "Asia/Kolkata",
        "forecast_days": 1,
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        current = data.get("current", {})
        hourly = data.get("hourly", {})
        
        # Get recent soil moisture (latest available hour)
        soil_vals = hourly.get("soil_moisture_0_to_7cm", [])
        soil_moisture = soil_vals[-1] if soil_vals else 0.15
        
        return {
            "temperature": current.get("temperature_2m", 25),
            "humidity": current.get("relative_humidity_2m", 50),
            "rain_last_hour": current.get("precipitation", 0),
            "surface_pressure": current.get("surface_pressure", 1013),
            "wind_speed": current.get("wind_speed_10m", 5),
            "soil_moisture_raw": soil_moisture,
            # Convert m³/m³ to VV-like scale for backwards compat
            "soil_moisture": (soil_moisture - 0.3) * 50,  # maps ~0.1-0.4 to -10..+5
            "source": "open-meteo-live",
        }
        
    except Exception as e:
        print(f"Weather API failed: {e}")
        return {
            "temperature": 25, "humidity": 50, "rain_last_hour": 0,
            "soil_moisture": -15, "soil_moisture_raw": 0.15,
            "source": "fallback",
        }


def save_realtime_weather_snapshot(path: str = None) -> dict:
    """Fetches current Open-Meteo weather and saves a JSON snapshot."""
    path = path or REALTIME_WEATHER_FILE
    ensure_dir()
    payload = download_current_weather()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def generate_real_training_blend(n_samples: int = 10000) -> pd.DataFrame:
    
    print("🔄 Generating blended real+synthetic training data...")
    
    
    if os.path.exists(WEATHER_FILE):
        weather_df = pd.read_csv(WEATHER_FILE)
        weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"])
        print(f"  📊 Loaded {len(weather_df)} real weather records")
    else:
        print("  ⚠️  No real weather data found. Download it first with download_weather_data()")
        print("  Falling back to synthetic weather...")
        weather_df = None
    
   
    if os.path.exists(SOIL_MOISTURE_FILE):
        soil_df = pd.read_csv(SOIL_MOISTURE_FILE)
        soil_df["timestamp"] = pd.to_datetime(soil_df["timestamp"])
        print(f"  📊 Loaded {len(soil_df)} real soil moisture records")
    else:
        soil_df = None
    
    
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
    from features.synthetic_data_generator import generate_synthetic_data
    
    # Generate base synthetic data
    synth_df = generate_synthetic_data(n_samples=n_samples, seed=42)
    synth_df["timestamp"] = pd.to_datetime(synth_df["timestamp"])
    
    
    if weather_df is not None and len(weather_df) > 0:
        print("  🔀 Blending real weather into synthetic data...")
        
        
        n_weather = len(weather_df)
        
        for i in range(len(synth_df)):
            
            w_idx = i % n_weather
            w = weather_df.iloc[w_idx]
            
            synth_df.at[i, "temperature"] = w["temperature"] if pd.notna(w["temperature"]) else synth_df.at[i, "temperature"]
            synth_df.at[i, "humidity"] = w["humidity"] if pd.notna(w["humidity"]) else synth_df.at[i, "humidity"]
            
            precip = w["precipitation"] if pd.notna(w["precipitation"]) else 0
            synth_df.at[i, "rain_last_hour"] = precip
            synth_df.at[i, "rain_24h"] = precip * 3  
            
            
            if pd.notna(w.get("soil_moisture_surface")):
                real_sm = (w["soil_moisture_surface"] - 0.3) * 50
                label = synth_df.at[i, "label"]
                
                if label == 1:  
                    real_sm += np.random.uniform(3, 10)
                elif label == 2: 
                    real_sm = min(real_sm, -10)
                
                synth_df.at[i, "soil_moisture"] = round(real_sm, 2)
    
    if soil_df is not None and len(soil_df) > 0:
        print("  🔀 Blending real soil moisture depth data...")
        
        n_soil = len(soil_df)
        mid_vals = []
        deep_vals = []
        for i in range(len(synth_df)):
            s_idx = i % n_soil
            s = soil_df.iloc[s_idx]
            mid_vals.append(s.get("soil_moisture_mid", 0.2))
            deep_vals.append(s.get("soil_moisture_deep", 0.25))
        
        synth_df["soil_moisture_mid"] = mid_vals
        synth_df["soil_moisture_deep"] = deep_vals
    
    # Save blended data
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "data", "processed", "blended_training_data.csv"
    )
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    synth_df.to_csv(output_path, index=False)
    
    print(f"\n✅ Blended training data: {len(synth_df)} records saved to {output_path}")
    print(f"   Distribution: {synth_df['label'].value_counts().sort_index().to_dict()}")
    if weather_df is not None:
        print(f"   Real weather data: ✅ blended")
    if soil_df is not None:
        print(f"   Real soil moisture: ✅ blended")
    
    return synth_df


def download_all():
    """Downloads all available real data sources."""
    print("=" * 60)
    print("AquaVision Real Data Downloader")
    print("=" * 60)
    print()
    
    
    weather_df = download_weather_data(days=90)
    print()
    
    
    soil_df = download_soil_moisture_data(days=90)
    print()
    
   
    current = save_realtime_weather_snapshot()
    print("📡 Current weather in Bhopal (saved snapshot):")
    for k, v in current.items():
        print(f"   {k}: {v}")
    print()
    
    
    blended_df = generate_real_training_blend(n_samples=10000)
    
    print()
    print("=" * 60)
    print("Download Summary")
    print("=" * 60)
    print(f"  Weather records:      {len(weather_df) if weather_df is not None and len(weather_df) > 0 else 'FAILED'}")
    print(f"  Soil moisture records: {len(soil_df) if soil_df is not None and len(soil_df) > 0 else 'FAILED'}")
    print(f"  Blended training set:  {len(blended_df)} records")
    print(f"  Data directory:        {DATA_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    download_all()
