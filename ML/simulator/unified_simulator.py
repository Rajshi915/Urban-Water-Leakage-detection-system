"""
AquaVision Unified Simulator
=============================
Production-level simulator that fuses:
1. Synthetic SCADA signals (Pressure, Flow, pH, Turbidity) — state-based
2. Real-time weather from Open-Meteo API (Rainfall, Temperature, Humidity)
3. Satellite Proxy layer (Soil Moisture with time-aware memory)

Outputs a unified JSON record every 1-2 seconds.
Supports controlled scenario injection via set_state().
"""

import time
import json
import random
import math
try:
    import requests
except ImportError:
    requests = None  # type: ignore
from datetime import datetime
from typing import Any, Dict, Optional, List
from collections import deque


# --- SCADA Baseline Parameters ---
NORMAL_PRESSURE = 45.0   # PSI
NORMAL_FLOW = 35.0       # LPM
NORMAL_PH = 7.0
NORMAL_TURBIDITY = 1.5
NORMAL_DO = 8.0          # mg/L dissolved oxygen

# --- Open-Meteo Config ---
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
DEFAULT_LAT = 23.2599    # Bhopal
DEFAULT_LON = 77.4126


# ====================================================
#  WEATHER FETCHER (Real-Time from Open-Meteo)
# ====================================================

class WeatherFetcher:
    """Fetches real-time weather. Caches for 60s to avoid API spam."""

    def __init__(self, lat: float = DEFAULT_LAT, lon: float = DEFAULT_LON):
        self.lat = lat
        self.lon = lon
        self._cache: Optional[Dict[str, Any]] = None
        self._cache_time: float = 0.0
        self._cache_ttl: float = 60.0  # seconds
        self.status: str = "INITIALIZING"
        self.last_error: Optional[str] = None

    def fetch(self) -> Dict[str, Any]:
        now = time.time()
        if self._cache is not None and (now - self._cache_time) < self._cache_ttl:
            return self._cache

        try:
            if requests is None:
                raise ImportError("requests library not installed")
            params = {
                "latitude": self.lat,
                "longitude": self.lon,
                "current": "temperature_2m,relative_humidity_2m,precipitation",
                "timezone": "Asia/Kolkata",
                "forecast_days": 1,
            }
            resp = requests.get(OPEN_METEO_URL, params=params, timeout=5)
            resp.raise_for_status()
            data = resp.json().get("current", {})

            result: Dict[str, Any] = {
                "temperature": data.get("temperature_2m", 28.0),
                "humidity": data.get("relative_humidity_2m", 55.0),
                "rainfall": data.get("precipitation", 0.0),
                "source": "open-meteo-live",
            }
            self._cache = result
            self._cache_time = now
            self.status = "ACTIVE"
            self.last_error = None
            return result

        except Exception as e:
            self.status = "DEGRADED"
            self.last_error = str(e)
            return {
                "temperature": 28.0 + random.uniform(-3, 3),
                "humidity": 55.0 + random.uniform(-10, 10),
                "rainfall": 0.0,
                "source": "fallback",
            }


# ====================================================
#  SATELLITE PROXY (Time-Aware Soil Moisture Model)
# ====================================================

class SatelliteProxy:
    """
    Computes satellite-informed soil moisture with time-aware memory.
    Uses a rolling window of past readings to simulate real ground
    saturation/drying behavior (soil doesn't flip instantly).
    """

    def __init__(self, history_size: int = 30):
        self._history: deque[float] = deque(maxlen=history_size)
        self._leak_active_seconds: float = 0.0
        self._moisture_score: float = 0.15      # baseline (dry soil)

    def update(self, rainfall: float, leak_active: bool, leak_severity: float = 0.0,
               dt_seconds: float = 2.0) -> Dict[str, Any]:
        """Update soil moisture model and return proxy reading."""

        # Track leak duration
        if leak_active:
            self._leak_active_seconds += dt_seconds
        else:
            self._leak_active_seconds = max(0.0, self._leak_active_seconds - dt_seconds * 0.3)

        # -- Weighted soil moisture computation --
        normalized_rainfall = min(1.0, rainfall / 10.0)

        leak_duration_minutes = self._leak_active_seconds / 60.0
        leak_duration_factor = min(1.0, leak_duration_minutes / 30.0)
        leak_factor = leak_duration_factor * max(0.3, leak_severity)

        # Instantaneous score
        instant_score = (0.5 * normalized_rainfall) + (0.5 * leak_factor)

        # Store in history for time-aware averaging
        self._history.append(instant_score)

        # Time-averaged score (soil has memory)
        avg_score = sum(self._history) / len(self._history)

        # Smooth transition toward averaged score
        alpha = 0.08
        self._moisture_score += alpha * (avg_score - self._moisture_score)

        # Natural decay when no inputs
        if not leak_active and rainfall < 0.5:
            self._moisture_score *= 0.995  # slow drying

        self._moisture_score = max(0.0, min(1.0, self._moisture_score))

        # Classify
        if self._moisture_score > 0.7:
            level = "HIGH"
        elif self._moisture_score > 0.4:
            level = "MEDIUM"
        else:
            level = "LOW"

        return {
            "soil_moisture_score": float(round(self._moisture_score, 4)),
            "soil_moisture_level": level,
            "rainfall_factor": float(round(normalized_rainfall, 4)),
            "leak_factor": float(round(leak_factor, 4)),
            "history_depth": len(self._history),
            "source": "satellite-proxy-v2",
        }


# ====================================================
#  SCADA SIMULATOR (State-Based)
# ====================================================

class SCADASimulator:
    """
    State-based SCADA signal generator.
    States: NORMAL, LEAK, THEFT, CONTAMINATION
    Signals transition smoothly with diurnal patterns & correlated noise.
    """

    STATES = ["NORMAL", "LEAK", "THEFT", "CONTAMINATION"]

    def __init__(self):
        self.state = "NORMAL"
        self._state_start = time.time()
        self._event_duration = 0
        self._auto_transition = True
        self._tick_count = 0

        # Smoothed sensor values
        self._pressure = NORMAL_PRESSURE
        self._flow = NORMAL_FLOW
        self._ph = NORMAL_PH
        self._turbidity = NORMAL_TURBIDITY
        self._do = NORMAL_DO

    @property
    def state_elapsed(self) -> float:
        return time.time() - self._state_start

    @property
    def leak_severity(self) -> float:
        """0.0-1.0 ramp indicating event intensity."""
        if self.state == "NORMAL":
            return 0.0
        return min(1.0, self.state_elapsed / 60.0)

    def set_state(self, state: str, duration_seconds: int = 120):
        """Manually trigger a scenario state."""
        state = state.upper()
        if state not in self.STATES:
            raise ValueError(f"Invalid state: {state}. Choose from {self.STATES}")
        self.state = state
        self._state_start = time.time()
        self._event_duration = duration_seconds
        self._auto_transition = False

    def tick(self) -> Dict[str, Any]:
        """Generate one SCADA reading based on current state."""
        self._tick_count += 1
        now = datetime.now()
        hour = now.hour + now.minute / 60.0

        # -- Auto state transitions --
        if self._auto_transition:
            self._auto_state_transition()
        elif self._event_duration > 0 and self.state_elapsed > self._event_duration:
            self.state = "NORMAL"
            self._state_start = time.time()
            self._auto_transition = True

        # -- Diurnal pattern --
        diurnal = (
            1.0
            + 0.25 * math.exp(-0.5 * ((hour - 8) / 1.5) ** 2)
            + 0.20 * math.exp(-0.5 * ((hour - 19) / 1.5) ** 2)
            - 0.15 * math.exp(-0.5 * ((hour - 3) / 2.0) ** 2)
        )

        common_noise = random.gauss(0, 0.3)

        target_pressure = NORMAL_PRESSURE * diurnal
        target_flow = NORMAL_FLOW * diurnal
        target_ph = NORMAL_PH
        target_turbidity = NORMAL_TURBIDITY
        target_do = NORMAL_DO

        severity = self.leak_severity

        if self.state == "LEAK":
            target_pressure -= severity * random.uniform(12, 28)
            target_flow += severity * random.uniform(15, 45)
            target_turbidity += severity * random.uniform(0.5, 4)

        elif self.state == "THEFT":
            target_flow -= severity * random.uniform(12, 25)
            target_pressure += severity * random.uniform(0, 3)

        elif self.state == "CONTAMINATION":
            if random.random() < 0.5:
                target_ph = random.uniform(5.0, 6.3)
            else:
                target_ph = random.uniform(8.7, 9.8)
            target_turbidity += severity * random.uniform(5, 20)
            target_do -= severity * random.uniform(2, 4)

        # -- Smooth transitions --
        alpha = 0.12
        self._pressure += alpha * (target_pressure - self._pressure) + common_noise * 0.5
        self._flow += alpha * (target_flow - self._flow) + common_noise
        self._ph += 0.05 * (target_ph - self._ph) + random.gauss(0, 0.01)
        self._turbidity += 0.08 * (target_turbidity - self._turbidity) + random.gauss(0, 0.03)
        self._do += 0.05 * (target_do - self._do) + random.gauss(0, 0.02)

        self._pressure = max(0.0, self._pressure)
        self._flow = max(0.0, self._flow)
        self._ph = max(4.0, min(10.0, self._ph))
        self._turbidity = max(0.1, self._turbidity)
        self._do = max(0.0, min(12.0, self._do))

        return {
            "pressure": float(round(self._pressure, 2)),
            "flow": float(round(self._flow, 2)),
            "ph": float(round(self._ph, 2)),
            "turbidity": float(round(self._turbidity, 2)),
            "dissolved_oxygen": float(round(self._do, 2)),
            "state": self.state,
            "state_elapsed_s": float(round(self.state_elapsed, 1)),
            "severity": float(round(severity, 3)),
        }

    def _auto_state_transition(self):
        elapsed = self.state_elapsed
        if self.state == "NORMAL" and elapsed > 30:
            if random.random() < 0.008:
                new_state = random.choices(
                    ["LEAK", "THEFT", "CONTAMINATION"],
                    weights=[0.5, 0.3, 0.2]
                )[0]
                duration = random.randint(30, 180)
                self.state = new_state
                self._state_start = time.time()
                self._event_duration = duration

        elif self.state != "NORMAL" and elapsed > self._event_duration:
            self.state = "NORMAL"
            self._state_start = time.time()
            self._event_duration = 0


# ====================================================
#  UNIFIED SIMULATOR ENGINE
# ====================================================

class UnifiedSimulator:
    """
    Master orchestrator: fuses SCADA + Weather + Satellite Proxy
    into a single unified record stream.
    """

    def __init__(self, lat: float = DEFAULT_LAT, lon: float = DEFAULT_LON,
                 interval_seconds: float = 2.0):
        self.scada = SCADASimulator()
        self.weather = WeatherFetcher(lat, lon)
        self.satellite = SatelliteProxy()
        self.interval = interval_seconds
        self._record_count: int = 0
        self._last_alert_time: float = 0.0    # rate limiting
        self._alert_cooldown: float = 10.0    # seconds between alerts

    def trigger_event(self, event_type: str, duration_seconds: int = 120):
        """Manually trigger a scenario (for demo/API use)."""
        self.scada.set_state(event_type.upper(), duration_seconds)

    def get_system_health(self) -> Dict[str, Any]:
        """Returns operational status of all subsystems."""
        return {
            "scada_feed": "ACTIVE",
            "weather_feed": self.weather.status,
            "weather_error": self.weather.last_error,
            "satellite_proxy": "SIMULATED",
            "simulator_state": self.scada.state,
            "records_generated": self._record_count,
            "interval_seconds": self.interval,
            "system_status": "DEGRADED" if self.weather.status == "DEGRADED" else "OPERATIONAL",
        }

    def should_emit_alert(self) -> bool:
        """Rate limiting: prevent alert spam."""
        now = time.time()
        if now - self._last_alert_time >= self._alert_cooldown:
            self._last_alert_time = now
            return True
        return False

    def generate_record(self) -> Dict[str, Any]:
        """Generate one unified data record from all sources."""
        self._record_count += 1

        # 1. SCADA signals
        scada = self.scada.tick()

        # 2. Real weather
        weather = self.weather.fetch()

        # 3. Satellite proxy
        is_leak = scada["state"] == "LEAK"
        satellite = self.satellite.update(
            rainfall=weather["rainfall"],
            leak_active=is_leak,
            leak_severity=scada["severity"],
            dt_seconds=self.interval,
        )

        # 4. Unified record
        return {
            "timestamp": datetime.now().isoformat(),
            "record_id": self._record_count,
            "pressure": scada["pressure"],
            "flow": scada["flow"],
            "ph": scada["ph"],
            "turbidity": scada["turbidity"],
            "dissolved_oxygen": scada["dissolved_oxygen"],
            "temperature": weather["temperature"],
            "humidity": weather["humidity"],
            "rainfall": weather["rainfall"],
            "weather_source": weather["source"],
            "soil_moisture_score": satellite["soil_moisture_score"],
            "soil_moisture_level": satellite["soil_moisture_level"],
            "satellite_source": satellite["source"],
            "system_state": scada["state"],
            "event_severity": scada["severity"],
            "event_elapsed_s": scada["state_elapsed_s"],
        }

    def run_stream(self, duration_seconds: int = 0, callback=None):
        """Run continuous simulation. duration_seconds=0 means forever."""
        print("=" * 60)
        print("AquaVision Unified Simulator")
        print("  Interval: {}s | Location: ({}, {})".format(
            self.interval, DEFAULT_LAT, DEFAULT_LON))
        print("=" * 60)

        start = time.time()
        try:
            while True:
                record = self.generate_record()

                state_marker = {
                    "NORMAL": "[OK]",
                    "LEAK": "[LEAK]",
                    "THEFT": "[THEFT]",
                    "CONTAMINATION": "[CONTAM]",
                }.get(record["system_state"], "[???]")

                print(
                    "  {} #{:04d} | "
                    "P={:5.1f} F={:5.1f} pH={:.1f} T={:.1f} | "
                    "Rain={:.1f}mm Soil={:6s} ({:.2f}) | {}".format(
                        state_marker, record["record_id"],
                        record["pressure"], record["flow"],
                        record["ph"], record["turbidity"],
                        record["rainfall"], record["soil_moisture_level"],
                        record["soil_moisture_score"], record["system_state"]
                    )
                )

                if callback:
                    callback(record)

                if duration_seconds > 0 and (time.time() - start) > duration_seconds:
                    print("\n  Simulation ended after {}s".format(duration_seconds))
                    break

                time.sleep(self.interval)

        except KeyboardInterrupt:
            print("\n  Simulation stopped. Generated {} records.".format(
                self._record_count))


# ====================================================
#  STANDALONE ENTRY POINT
# ====================================================

if __name__ == "__main__":
    sim = UnifiedSimulator(interval_seconds=2.0)
    sim.run_stream(duration_seconds=60)
