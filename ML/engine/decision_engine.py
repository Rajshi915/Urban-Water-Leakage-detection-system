"""
AquaVision Decision Engine v2
==============================
Converts unified sensor data into actionable decisions with:
- Multi-signal anomaly classification (Leak / Theft / Contamination / Normal)
- Confidence scoring
- Human-readable reasoning (explainable AI)
- Time-to-failure estimation
- Recommended actions

Every output answers: WHAT happened, WHY we think so, and WHAT to do.
"""

import time
import math
from typing import Dict, List, Optional
from config import (
    CONFIDENCE_THRESHOLD_HIGH,
    CONFIDENCE_THRESHOLD_MEDIUM,
    ESTIMATED_WATER_COST_PER_M3,
)


# ─── Baseline thresholds ──────────────────────────────
PRESSURE_NORMAL = 45.0
FLOW_NORMAL = 35.0
PH_NORMAL = 7.0
PH_SAFE_LOW = 6.5
PH_SAFE_HIGH = 8.5
TURBIDITY_NORMAL = 1.5
TURBIDITY_WARNING = 5.0
DO_NORMAL = 8.0
DO_WARNING = 5.0


def classify_and_explain(record: Dict) -> Dict:
    """
    Master classification function.
    Takes a unified simulator record and returns a full decision.
    
    Args:
        record: dict from UnifiedSimulator.generate_record()
    
    Returns:
        {
            "classification": "LEAK" | "THEFT" | "CONTAMINATION" | "NORMAL",
            "confidence": 0.0-1.0,
            "severity": "INFO" | "WARNING" | "CRITICAL" | "EMERGENCY",
            "reasons": ["reason1", "reason2", ...],
            "estimated_loss_liters_per_hr": float,
            "estimated_cost_per_hr": float,
            "time_to_escalation_min": float | None,
            "soil_moisture_status": str,
            "recommended_actions": ["action1", ...],
            "data_sources_used": ["source1", ...],
        }
    """

    pressure = record.get("pressure", PRESSURE_NORMAL)
    flow = record.get("flow", FLOW_NORMAL)
    ph = record.get("ph", PH_NORMAL)
    turbidity = record.get("turbidity", TURBIDITY_NORMAL)
    do_val = record.get("dissolved_oxygen", DO_NORMAL)
    rainfall = record.get("rainfall", 0.0)
    soil_score = record.get("soil_moisture_score", 0.15)
    soil_level = record.get("soil_moisture_level", "LOW")

    # ─── Compute deltas from baseline ──────────────────
    pressure_drop_pct = max(0.0, float(PRESSURE_NORMAL - pressure) / PRESSURE_NORMAL * 100)
    flow_increase_pct = max(0.0, float(flow - FLOW_NORMAL) / FLOW_NORMAL * 100)
    flow_decrease_pct = max(0.0, float(FLOW_NORMAL - flow) / FLOW_NORMAL * 100)
    ph_deviation = abs(ph - PH_NORMAL)
    turbidity_excess = max(0.0, float(turbidity - TURBIDITY_NORMAL))
    do_deficit = max(0.0, float(DO_NORMAL - do_val))

    reasons = []
    scores = {
        "leak": 0.0,
        "theft": 0.0,
        "contamination": 0.0,
    }

    # ═══════════════════════════════════════════════════
    #  LEAK SCORING
    # ═══════════════════════════════════════════════════

    if pressure_drop_pct > 10:
        points = min(0.4, pressure_drop_pct / 80.0)
        scores["leak"] += points
        reasons.append(f"Pressure dropped by {pressure_drop_pct:.0f}% (baseline: {PRESSURE_NORMAL} PSI)")

    if flow_increase_pct > 15:
        points = min(0.3, flow_increase_pct / 100.0)
        scores["leak"] += points
        reasons.append(f"Flow increased by {flow_increase_pct:.0f}% above normal")

    if soil_level in ("HIGH", "MEDIUM") and rainfall < 2.0:
        points = 0.2 if soil_level == "HIGH" else 0.1
        scores["leak"] += points
        reasons.append(
            f"Soil moisture {soil_level} ({soil_score:.2f}) despite low rainfall ({rainfall:.1f}mm)"
        )

    if turbidity_excess > 1.0 and pressure_drop_pct > 5:
        scores["leak"] += 0.1
        reasons.append(f"Turbidity spiked to {turbidity:.1f} NTU (soil ingress likely)")

    # ═══════════════════════════════════════════════════
    #  THEFT SCORING
    # ═══════════════════════════════════════════════════

    if flow_decrease_pct > 20:
        points = min(0.5, flow_decrease_pct / 80.0)
        scores["theft"] += points
        reasons.append(f"Flow dropped by {flow_decrease_pct:.0f}% (illegal extraction suspected)")

    if flow_decrease_pct > 10 and pressure_drop_pct < 5:
        scores["theft"] += 0.2
        reasons.append("Flow decreased but pressure stable (theft signature)")

    if soil_level == "LOW" and flow_decrease_pct > 15:
        scores["theft"] += 0.1
        reasons.append("Soil moisture LOW — no ground leak indicated")

    # ═══════════════════════════════════════════════════
    #  CONTAMINATION SCORING
    # ═══════════════════════════════════════════════════

    if ph < PH_SAFE_LOW:
        points = min(0.4, (PH_SAFE_LOW - ph) / 2.0)
        scores["contamination"] += points
        reasons.append(f"pH dangerously low at {ph:.1f} (acidic contamination)")
    elif ph > PH_SAFE_HIGH:
        points = min(0.4, (ph - PH_SAFE_HIGH) / 2.0)
        scores["contamination"] += points
        reasons.append(f"pH dangerously high at {ph:.1f} (alkaline contamination)")

    if turbidity > TURBIDITY_WARNING:
        points = min(0.3, turbidity_excess / 20.0)
        scores["contamination"] += points
        reasons.append(f"Turbidity at {turbidity:.1f} NTU (exceeds safe limit {TURBIDITY_WARNING})")

    if do_val < DO_WARNING:
        points = min(0.3, do_deficit / 5.0)
        scores["contamination"] += points
        reasons.append(f"Dissolved oxygen at {do_val:.1f} mg/L (below {DO_WARNING} mg/L)")

    # ═══════════════════════════════════════════════════
    #  FINAL CLASSIFICATION
    # ═══════════════════════════════════════════════════

    max_score = float(max(scores.values()))
    if max_score < 0.15:
        classification = "NORMAL"
        confidence = max(0.0, 1.0 - max_score * 3)  # high confidence it's normal
        reasons = ["All sensor readings within normal range"]
    else:
        classification = max(scores, key=lambda k: scores[k]).upper()
        confidence = min(1.0, max_score)

    # ─── Severity ──────────────────────────────────────
    severity = _compute_severity(classification, confidence, rainfall)

    # ─── Estimated loss (for leaks) ────────────────────
    loss_lph = 0.0
    cost_hr = 0.0
    if classification == "LEAK":
        excess_flow = max(0, flow - FLOW_NORMAL)
        loss_lph = excess_flow * 60   # LPM → L/hr
        cost_hr = (loss_lph / 1000.0) * ESTIMATED_WATER_COST_PER_M3

    # ─── Time to escalation ────────────────────────────
    escalation_min = _estimate_escalation(classification, confidence, record)

    # ─── Recommended actions ───────────────────────────
    actions = _generate_actions(classification, severity, confidence, soil_level)

    # ─── Data sources used ─────────────────────────────
    sources = ["SCADA-simulator"]
    weather_src = record.get("weather_source", "unknown")
    if weather_src != "unknown":
        sources.append(f"weather:{weather_src}")
    sat_src = record.get("satellite_source", "unknown")
    if sat_src != "unknown":
        sources.append(f"satellite:{sat_src}")

    return {
        "classification": classification,
        "confidence": float(f"{confidence:.4f}"),
        "severity": severity,
        "reasons": reasons,
        "estimated_loss_liters_per_hr": float(f"{loss_lph:.1f}"),
        "estimated_cost_per_hr_usd": float(f"{cost_hr:.2f}"),
        "time_to_escalation_min": escalation_min,
        "soil_moisture_status": f"{soil_level} ({soil_score:.2f})",
        "recommended_actions": actions,
        "data_sources_used": sources,
        "requires_immediate_action": severity in ("CRITICAL", "EMERGENCY"),
        "scores": {k: float(f"{v:.4f}") for k, v in scores.items()},
    }


def _compute_severity(classification: str, confidence: float, rainfall: float) -> str:
    """Compute severity from classification + confidence."""
    if classification == "NORMAL":
        return "INFO"
    if classification == "CONTAMINATION" and confidence > 0.5:
        return "EMERGENCY"
    if confidence > CONFIDENCE_THRESHOLD_HIGH:
        return "EMERGENCY" if classification == "LEAK" else "CRITICAL"
    if confidence > CONFIDENCE_THRESHOLD_MEDIUM:
        if rainfall > 5 and classification == "LEAK":
            return "WARNING"  # might be rain-induced
        return "CRITICAL"
    if confidence > 0.3:
        return "WARNING"
    return "INFO"


def _estimate_escalation(classification: str, confidence: float, record: Dict) -> Optional[float]:
    """
    Estimate minutes until the situation escalates.
    Returns None for NORMAL.
    """
    if classification == "NORMAL":
        return None

    elapsed = record.get("event_elapsed_s", 0)
    severity_factor = max(0.1, record.get("event_severity", 0.5))

    if classification == "LEAK":
        # Pipe failure accelerates over time
        base_time = 45 - (confidence * 30)  # higher confidence = less time
        val = max(2.0, base_time - elapsed / 60.0)
        return float(f"{val:.1f}")

    elif classification == "THEFT":
        val = max(5.0, 60 - elapsed / 60.0)
        return float(f"{val:.1f}")

    elif classification == "CONTAMINATION":
        # Contamination is urgent
        base_time = 20 - (confidence * 15)
        val = max(1.0, base_time)
        return float(f"{val:.1f}")

    return None


def _generate_actions(classification: str, severity: str,
                      confidence: float, soil_level: str) -> List[str]:
    """Generate context-aware recommended actions."""
    actions = []

    if classification == "NORMAL":
        actions.append("Continue standard monitoring")
        return actions

    if classification == "LEAK":
        if severity == "EMERGENCY":
            actions.extend([
                "IMMEDIATE: Dispatch emergency crew",
                "Close isolation valves in affected zone",
                "Activate backup water supply",
                "Alert residents of potential service disruption",
            ])
        elif severity == "CRITICAL":
            actions.extend([
                "URGENT: Schedule repair crew within 1 hour",
                "Increase sensor polling frequency",
                "Monitor adjacent junction pressures",
            ])
        else:
            actions.extend([
                "MONITOR: Track pressure trend for next 15 minutes",
                "Cross-check with weather forecast (rain may cause false positive)",
            ])

        if soil_level == "HIGH":
            actions.append("Satellite proxy confirms ground saturation — high leak probability")

    elif classification == "THEFT":
        if severity in ("CRITICAL", "EMERGENCY"):
            actions.extend([
                "ALERT: Notify water authority enforcement unit",
                "Compare flow patterns with billing records",
                "Dispatch inspection team to flagged zone",
            ])
        else:
            actions.extend([
                "Log anomaly for trend analysis",
                "Review consumption patterns in this sector",
            ])

    elif classification == "CONTAMINATION":
        actions.extend([
            "EMERGENCY: Issue DO NOT DRINK advisory",
            "Collect water samples at downstream nodes",
            "Contact health department",
            "Flush affected pipeline segments",
        ])

    return actions


# ═══════════════════════════════════════════════════════
#  INTEGRATION HELPER
# ═══════════════════════════════════════════════════════

def process_live_record(record: Dict) -> Dict:
    """
    Convenience function: takes a unified simulator record,
    returns the complete decision with the original data merged.
    """
    decision = classify_and_explain(record)
    return {
        "timestamp": record.get("timestamp"),
        "sensor_data": {
            "pressure": record.get("pressure"),
            "flow": record.get("flow"),
            "ph": record.get("ph"),
            "turbidity": record.get("turbidity"),
        },
        "environment": {
            "temperature": record.get("temperature"),
            "humidity": record.get("humidity"),
            "rainfall": record.get("rainfall"),
            "soil_moisture": {
                "score": record.get("soil_moisture_score"),
                "level": record.get("soil_moisture_level"),
            },
        },
        "decision": decision,
    }


def generate_decision(
    anomaly: bool = False,
    confidence: float = 0.0,
    leak_locations: Optional[List[Dict]] = None,
    soil_moisture: Optional[float] = None,
    rainfall: float = 0.0,
    models_used: Optional[List[str]] = None,
    pipe_info: Optional[Dict] = None,
) -> Dict:
    """
    Backward-compatible API entrypoint expected by `api/main.py`.
    Converts older multi-model signal inputs to the v2 decision payload.
    """
    leak_locations = leak_locations or []
    models_used = models_used or []
    pipe_info = pipe_info or {}

    if not anomaly:
        return {
            "classification": "NORMAL",
            "severity": "INFO",
            "confidence": float(confidence),
            "pipe_segment": pipe_info.get("link_id") or "N/A",
            "reasons": ["No anomaly detected by ensemble models"],
            "recommended_actions": ["Continue standard monitoring"],
            "estimated_loss_liters_per_hr": 0.0,
            "estimated_cost_per_hr": 0.0,
            "contamination_risk": "LOW",
            "data_sources_used": models_used,
        }

    # Heuristic conversion from older signals to v2-like semantics.
    soil_score = float(soil_moisture) if soil_moisture is not None else 0.15
    soil_level = "HIGH" if soil_score > 0.7 else "MEDIUM" if soil_score > 0.4 else "LOW"
    pipe_segment = pipe_info.get("link_id") or (leak_locations[0].get("node") if leak_locations else "J15")

    if soil_level in ("HIGH", "MEDIUM") and rainfall < 2.0:
        classification = "LEAK"
        contamination_risk = "MEDIUM"
    elif rainfall >= 8.0:
        classification = "NORMAL"
        contamination_risk = "LOW"
    else:
        classification = "THEFT"
        contamination_risk = "LOW"

    if classification == "LEAK":
        severity = "CRITICAL" if confidence >= 0.8 else "WARNING"
        est_loss = float(1200 * max(0.3, confidence))
    elif classification == "THEFT":
        severity = "WARNING" if confidence >= 0.6 else "INFO"
        est_loss = float(700 * max(0.3, confidence))
    else:
        severity = "INFO"
        est_loss = 0.0

    est_cost = float((est_loss / 1000.0) * ESTIMATED_WATER_COST_PER_M3)

    reasons = [
        f"Ensemble anomaly flag is active (confidence {confidence:.0%})",
        f"Soil moisture context: {soil_level} ({soil_score:.2f}) with rainfall {rainfall:.1f}mm",
        f"Top inferred segment: {pipe_segment}",
    ]

    actions = _generate_actions(classification, severity, float(confidence), soil_level)

    return {
        "classification": classification,
        "severity": severity,
        "confidence": float(confidence),
        "pipe_segment": pipe_segment,
        "reasons": reasons,
        "recommended_actions": actions,
        "estimated_loss_liters_per_hr": float(f"{est_loss:.1f}"),
        "estimated_cost_per_hr": float(f"{est_cost:.2f}"),
        "contamination_risk": contamination_risk,
        "data_sources_used": models_used,
        "leak_locations": leak_locations,
    }


if __name__ == "__main__":
    # Quick test with sample data
    test_records = [
        {
            "pressure": 45.0, "flow": 35.0, "ph": 7.0, "turbidity": 1.5,
            "dissolved_oxygen": 8.0, "rainfall": 0.0,
            "soil_moisture_score": 0.15, "soil_moisture_level": "LOW",
            "weather_source": "open-meteo-live", "satellite_source": "satellite-proxy-v2",
            "event_severity": 0.0, "event_elapsed_s": 0,
        },
        {
            "pressure": 28.0, "flow": 55.0, "ph": 7.1, "turbidity": 4.2,
            "dissolved_oxygen": 7.5, "rainfall": 0.5,
            "soil_moisture_score": 0.72, "soil_moisture_level": "HIGH",
            "weather_source": "open-meteo-live", "satellite_source": "satellite-proxy-v2",
            "event_severity": 0.8, "event_elapsed_s": 45,
        },
        {
            "pressure": 46.0, "flow": 18.0, "ph": 7.0, "turbidity": 1.3,
            "dissolved_oxygen": 8.2, "rainfall": 0.0,
            "soil_moisture_score": 0.10, "soil_moisture_level": "LOW",
            "weather_source": "open-meteo-live", "satellite_source": "satellite-proxy-v2",
            "event_severity": 0.6, "event_elapsed_s": 30,
        },
        {
            "pressure": 44.0, "flow": 34.0, "ph": 5.2, "turbidity": 15.0,
            "dissolved_oxygen": 3.5, "rainfall": 0.0,
            "soil_moisture_score": 0.20, "soil_moisture_level": "LOW",
            "weather_source": "open-meteo-live", "satellite_source": "satellite-proxy-v2",
            "event_severity": 0.9, "event_elapsed_s": 50,
        },
    ]

    labels = ["NORMAL", "LEAK", "THEFT", "CONTAMINATION"]
    print("=" * 60)
    print("AquaVision Decision Engine v2 — Test Suite")
    print("=" * 60)

    for i, (rec, expected) in enumerate(zip(test_records, labels)):
        result = classify_and_explain(rec)
        status = "✅" if result["classification"] == expected else "❌"
        print(f"\n{status} Test {i+1}: Expected={expected}  Got={result['classification']}  "
              f"Confidence={result['confidence']:.2f}  Severity={result['severity']}")
        print(f"   Reasons:")
        for r in result["reasons"]:
            print(f"     • {r}")
        print(f"   Actions: {result['recommended_actions'][:2]}")
        if result["time_to_escalation_min"]:
            print(f"   ⏱ Escalation in: {result['time_to_escalation_min']} min")
