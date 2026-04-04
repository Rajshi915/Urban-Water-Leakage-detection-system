
from typing import Dict, List, Any, Optional
import random



PIPE_METADATA: Dict[str, Dict[str, Any]] = {}


def initialize_pipe_metadata(G: Any) -> Dict[str, Dict[str, Any]]:
    
    global PIPE_METADATA

    random.seed(42)
    materials = ["Cast Iron", "Ductile Iron", "PVC", "HDPE", "Concrete"]
    soil_types = ["clay", "sand", "rock", "mixed"]

    for u, v, data in G.edges(data=True):
        link_id = str(data.get("link_id", f"{u}-{v}"))
        PIPE_METADATA[link_id] = {
            "link_id": link_id,
            "source": u,
            "target": v,
            "diameter": float(data.get("diameter", 0.2)),
            "length": float(data.get("length", 100.0)),
            "material": str(random.choice(materials)),
            "age_years": int(random.randint(5, 50)),
            "last_inspection_years": int(random.randint(0, 10)),
            "soil_type": str(random.choice(soil_types)),
            "traffic_load": str(random.choice(["low", "medium", "high"])),
            "previous_failures": int(random.randint(0, 3)),
            "pressure_cycles_daily": int(random.randint(2, 20)),
        }

    return PIPE_METADATA


def score_pipe_risk(pipe_id: str) -> Dict[str, Any]:
    
    if pipe_id not in PIPE_METADATA:
        return {"pipe_id": pipe_id, "risk_score": 0.0, "error": "Pipe not found in metadata"}

    pipe = PIPE_METADATA[pipe_id]
    score: float = 0.0

    
    age = float(pipe["age_years"])
    score += min(25.0, age * 0.5)

    
    material_risk: Dict[str, float] = {
        "Cast Iron": 20.0, "Concrete": 15.0, "Ductile Iron": 10.0,
        "PVC": 5.0, "HDPE": 3.0,
    }
    score += material_risk.get(str(pipe["material"]), 10.0)

    
    score += float(pipe["previous_failures"]) * 7.0

    
    pressure_cycles = float(pipe["pressure_cycles_daily"])
    score += min(15.0, pressure_cycles * 0.8)

    
    soil_risk: Dict[str, float] = {"clay": 10.0, "mixed": 6.0, "sand": 4.0, "rock": 2.0}
    score += soil_risk.get(str(pipe["soil_type"]), 5.0)

    
    inspection_gap = float(pipe["last_inspection_years"])
    score += min(10.0, inspection_gap * 1.5)

    # Normalize to 0-100
    score = min(100.0, score)

    # Risk category
    category: str = "LOW"
    if score >= 70:
        category = "HIGH"
    elif score >= 40:
        category = "MEDIUM"

    return {
        "pipe_id": pipe_id,
        "risk_score": float(f"{score:.1f}"),

        "risk_category": category,
        "failure_probability": float(f"{score / 100.0:.3f}"),

        "contributing_factors": {
            "age_years": int(pipe["age_years"]),
            "material": str(pipe["material"]),
            "previous_failures": int(pipe["previous_failures"]),
            "pressure_cycles_daily": int(pipe["pressure_cycles_daily"]),
            "soil_type": str(pipe["soil_type"]),
            "last_inspection_years": int(pipe["last_inspection_years"]),
        },
        "recommendation": _get_recommendation(category, pipe),
    }


def score_all_pipes() -> List[Dict[str, Any]]:
    """Scores all pipes in the network and returns sorted by risk."""
    if not PIPE_METADATA:
        return []

    results: List[Dict[str, Any]] = []
    for pipe_id in PIPE_METADATA:
        results.append(score_pipe_risk(pipe_id))

    results.sort(key=lambda r: float(r["risk_score"]), reverse=True)
    return results


def _get_recommendation(category: str, pipe: Dict[str, Any]) -> str:
    """Generate maintenance recommendation based on risk level."""
    if category == "HIGH":
        return (
            f"Priority replacement recommended. "
            f"{pipe['material']} pipe is {pipe['age_years']} years old "
            f"with {pipe['previous_failures']} previous failures."
        )
    elif category == "MEDIUM":
        return (
            f"Schedule inspection within 6 months. "
            f"Monitor pressure patterns closely."
        )
    return "Standard maintenance schedule."


def get_risk_summary() -> Dict[str, Any]:
    """Returns network-wide risk summary."""
    all_scores = score_all_pipes()
    if not all_scores:
        return {"status": "no_data"}

    high = sum(1 for s in all_scores if s["risk_category"] == "HIGH")
    medium = sum(1 for s in all_scores if s["risk_category"] == "MEDIUM")
    low = sum(1 for s in all_scores if s["risk_category"] == "LOW")

    avg_score = 0.0
    if all_scores:
        avg_score = sum(float(s["risk_score"]) for s in all_scores) / len(all_scores)

    return {
        "total_pipes": len(all_scores),
        "high_risk": high,
        "medium_risk": medium,
        "low_risk": low,
        "avg_risk_score": float(f"{avg_score:.1f}"),
        "top_5_critical": [all_scores[i] for i in range(min(5, len(all_scores)))],

    }
