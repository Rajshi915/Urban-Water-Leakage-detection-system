"""
Alert Manager
Handles alert creation, prioritization, and notification routing.
Ready for SMS/webhook integration.
"""

from datetime import datetime
from typing import Dict, List, Optional
from config import ALERT_LEVELS


# In-memory alert store (in production → Redis/PostgreSQL)
_alerts: List[Dict] = []

ALERT_STATES = ["DETECTED", "DISPATCHED", "IN_PROGRESS", "RESOLVED"]
_VALID_TRANSITIONS = {
    "DETECTED": {"DETECTED", "DISPATCHED", "RESOLVED"},
    "DISPATCHED": {"DISPATCHED", "IN_PROGRESS", "RESOLVED"},
    "IN_PROGRESS": {"IN_PROGRESS", "RESOLVED"},
    "RESOLVED": {"RESOLVED"},
}


def create_alert(
    severity: str,
    title: str,
    message: str,
    pipe_id: Optional[str] = None,
    location: Optional[Dict] = None,
    decision: Optional[Dict] = None,
    health_metrics: Optional[Dict] = None,
) -> Dict:
    """
    Creates a new alert and adds it to the alert queue.
    """
    alert = {
        "id": f"ALT-{len(_alerts) + 1:04d}",
        "timestamp": datetime.now().isoformat(),
        "severity": severity.upper(),
        "priority": ALERT_LEVELS.get(severity.upper(), {}).get("priority", 0),
        "title": title,
        "message": message,
        "pipe_id": pipe_id,
        "location": location,
        "decision": decision,
        "health_score": health_metrics.get("health_score", 100) if health_metrics else 100,
        "failure_probability": health_metrics.get("failure_probability", 0) if health_metrics else 0,
        "risk_level": health_metrics.get("risk_level", "LOW") if health_metrics else "LOW",
        "estimated_failure_time": health_metrics.get("estimated_failure_time", "Stable") if health_metrics else "Stable",
        "risk_reasons": health_metrics.get("reasons", []) if health_metrics else [],
        "acknowledged": False,
        "resolved": False,
        "lifecycle_state": "DETECTED",
        "detected_at": datetime.now().isoformat(),
    }

    _alerts.append(alert)
    _route_notification(alert)

    return alert


def get_active_alerts(severity_filter: Optional[str] = None) -> List[Dict]:
    """Returns unresolved alerts, optionally filtered by severity."""
    active = [a for a in _alerts if not a["resolved"]]

    if severity_filter:
        active = [a for a in active if a["severity"] == severity_filter.upper()]

    # Sort by priority (highest first), then timestamp (newest first)
    active.sort(key=lambda a: (-a["priority"], a["timestamp"]), reverse=False)
    return active


def acknowledge_alert(alert_id: str) -> bool:
    """Mark an alert as acknowledged by an operator."""
    for alert in _alerts:
        if alert["id"] == alert_id:
            alert["acknowledged"] = True
            alert["acknowledged_at"] = datetime.now().isoformat()
            if not alert.get("resolved", False):
                alert["lifecycle_state"] = "DISPATCHED"
                alert["dispatched_at"] = datetime.now().isoformat()
            return True
    return False


def resolve_alert(alert_id: str, resolution: str = "") -> bool:
    """Mark an alert as resolved."""
    for alert in _alerts:
        if alert["id"] == alert_id:
            alert["resolved"] = True
            alert["resolved_at"] = datetime.now().isoformat()
            alert["resolution"] = resolution
            alert["lifecycle_state"] = "RESOLVED"
            return True
    return False


def update_alert_state(alert_id: str, new_state: str, resolution: str = "") -> bool:
    """Update lifecycle state using controlled transitions."""
    normalized = new_state.upper()
    if normalized not in ALERT_STATES:
        return False

    for alert in _alerts:
        if alert["id"] != alert_id:
            continue

        current = alert.get("lifecycle_state", "DETECTED")
        if normalized not in _VALID_TRANSITIONS.get(current, {current}):
            return False

        alert["lifecycle_state"] = normalized
        now = datetime.now().isoformat()

        if normalized == "DISPATCHED":
            alert["acknowledged"] = True
            alert["acknowledged_at"] = now
            alert["dispatched_at"] = now
        elif normalized == "IN_PROGRESS":
            if not alert.get("acknowledged", False):
                alert["acknowledged"] = True
                alert["acknowledged_at"] = now
            if "dispatched_at" not in alert:
                alert["dispatched_at"] = now
            alert["in_progress_at"] = now
        elif normalized == "RESOLVED":
            alert["resolved"] = True
            alert["resolved_at"] = now
            alert["resolution"] = resolution

        return True

    return False


def create_alert_from_decision(decision: Dict) -> Optional[Dict]:
    """
    Automatically creates an alert from a decision engine output.
    Only creates alerts for WARNING severity and above.
    """
    severity = decision.get("severity", "INFO")
    if severity == "INFO":
        return None

    pipe_id = decision.get("pipe_segment", "unknown")
    confidence = decision.get("confidence", 0)
    cost = decision.get("estimated_cost_per_hr", 0)

    title = f"Leak detected at {pipe_id}"
    message = (
        f"Anomaly confidence: {confidence:.0%}\n"
        f"Estimated loss: ${cost:.2f}/hr\n"
        f"Contamination risk: {decision.get('contamination_risk', 'unknown')}\n"
        f"Actions: {'; '.join(decision.get('recommended_actions', [])[:3])}"
    )

    return create_alert(
        severity=severity,
        title=title,
        message=message,
        pipe_id=pipe_id,
        decision=decision,
        health_metrics=decision.get("health_metrics"),
    )


def _route_notification(alert: Dict):
    """
    Routes alert to appropriate notification channels.
    In production: SMS (Twilio), Webhook (Slack/Teams), Email.
    Currently: prints to console.
    """
    severity = alert["severity"]
    prefix = f"[{severity}]"

    if severity in ["EMERGENCY", "CRITICAL"]:
        # In production: send SMS + webhook
        print(f"🚨 {prefix} {alert['title']}")
        print(f"   → Would send SMS to on-call engineer")
        print(f"   → Would post to #alerts Slack channel")
    elif severity == "WARNING":
        print(f"⚠️  {prefix} {alert['title']}")
        print(f"   → Would post to #monitoring channel")
    else:
        print(f"ℹ️  {prefix} {alert['title']}")


def get_alert_summary() -> Dict:
    """Returns alert statistics."""
    active = [a for a in _alerts if not a["resolved"]]
    return {
        "total_alerts": len(_alerts),
        "active": len(active),
        "resolved": len(_alerts) - len(active),
        "by_severity": {
            sev: len([a for a in active if a["severity"] == sev])
            for sev in ALERT_LEVELS
        },
    }
