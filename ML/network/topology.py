"""
Water Network Topology Analysis
Graph-based utilities for identifying critical infrastructure and leak localization.
"""

import networkx as nx
from typing import List, Dict, Optional


def get_sensor_neighborhood(G: nx.DiGraph, node: str, hops: int = 2) -> List[str]:
    """
    Returns all nodes within `hops` distance from the given node.
    Useful for narrowing down leak location after anomaly detection.
    """
    if node not in G:
        return []

    # BFS up to `hops` depth (ignoring direction for water networks)
    undirected = G.to_undirected()
    neighborhood = set()
    current_level = {node}

    for _ in range(hops):
        next_level = set()
        for n in current_level:
            for neighbor in undirected.neighbors(n):
                if neighbor not in neighborhood and neighbor != node:
                    next_level.add(neighbor)
        neighborhood.update(next_level)
        current_level = next_level

    return list(neighborhood)


def compute_centrality(G: nx.DiGraph) -> Dict[str, float]:
    """
    Computes betweenness centrality for all nodes.
    High centrality = critical junction (many flow paths go through it).
    Failure at high-centrality nodes causes widespread disruption.
    """
    undirected = G.to_undirected()
    return nx.betweenness_centrality(undirected)


def get_critical_pipes(G: nx.DiGraph, top_n: int = 10) -> List[Dict]:
    """
    Identifies the most critical pipes in the network.
    Uses edge betweenness centrality — pipes with highest values
    carry the most flow paths and are most impactful if they fail.
    """
    undirected = G.to_undirected()
    edge_centrality = nx.edge_betweenness_centrality(undirected)

    pipes = []
    for (u, v), centrality in edge_centrality.items():
        edge_data = G.get_edge_data(u, v) or G.get_edge_data(v, u) or {}
        pipes.append({
            "source": u,
            "target": v,
            "link_id": edge_data.get("link_id", f"{u}->{v}"),
            "link_type": edge_data.get("link_type", "unknown"),
            "length": edge_data.get("length", 0),
            "diameter": edge_data.get("diameter", 0),
            "centrality": round(centrality, 4),
        })

    pipes.sort(key=lambda p: p["centrality"], reverse=True)
    return pipes[:top_n]


def get_leak_candidates(
    G: nx.DiGraph,
    anomaly_nodes: List[str],
    hops: int = 2,
) -> List[Dict]:
    """
    Given nodes where anomalies were detected, ranks nearby pipes
    by likelihood of being the leak source.
    
    Scoring:
    - Pipes connecting to multiple anomaly nodes score higher
    - Pipes in the neighborhood of anomaly clusters score higher
    - Larger diameter pipes contribute more loss volume
    """
    if not anomaly_nodes:
        return []

    # Expand neighborhood around anomaly nodes
    suspect_nodes = set(anomaly_nodes)
    for node in anomaly_nodes:
        neighbors = get_sensor_neighborhood(G, node, hops)
        suspect_nodes.update(neighbors)

    # Score each pipe in the suspect region
    candidates = []
    for u, v, data in G.edges(data=True):
        if u not in suspect_nodes and v not in suspect_nodes:
            continue

        # Score based on proximity to anomaly nodes
        score = 0.0
        if u in anomaly_nodes:
            score += 0.5
        if v in anomaly_nodes:
            score += 0.5
        if u in suspect_nodes:
            score += 0.2
        if v in suspect_nodes:
            score += 0.2

        # Larger pipes = more water loss potential
        diameter = data.get("diameter", 0.1)
        score *= (1 + diameter)

        candidates.append({
            "link_id": data.get("link_id", f"{u}->{v}"),
            "source": u,
            "target": v,
            "diameter": diameter,
            "length": data.get("length", 0),
            "leak_score": round(score, 3),
        })

    candidates.sort(key=lambda c: c["leak_score"], reverse=True)
    return candidates


def compute_flow_paths(G: nx.DiGraph, source: str = "R1") -> Dict[str, List[str]]:
    """
    Computes shortest flow paths from source (reservoir) to all junctions.
    Useful for understanding water supply routes and rerouting options.
    """
    undirected = G.to_undirected()
    paths = {}

    for node in G.nodes():
        if node == source:
            continue
        try:
            path = nx.shortest_path(undirected, source, node)
            paths[node] = path
        except nx.NetworkXNoPath:
            paths[node] = []

    return paths


def find_isolation_valves(G: nx.DiGraph, leak_pipe: str) -> Dict:
    """
    Given a leaking pipe, identifies which valves/connections to close
    to isolate the leak with minimal service disruption.
    
    Returns the pipe endpoints and alternative supply routes.
    """
    # Find the pipe
    for u, v, data in G.edges(data=True):
        if data.get("link_id") == leak_pipe:
            # Find alternative paths that don't use this pipe
            G_temp = G.copy()
            G_temp.remove_edge(u, v)

            undirected = G_temp.to_undirected()
            affected_nodes = []
            reroutable_nodes = []

            for node in [u, v]:
                try:
                    nx.shortest_path(undirected, "R1", node)
                    reroutable_nodes.append(node)
                except nx.NetworkXNoPath:
                    affected_nodes.append(node)

            return {
                "leak_pipe": leak_pipe,
                "isolate_nodes": [u, v],
                "affected_nodes": affected_nodes,
                "reroutable_nodes": reroutable_nodes,
                "can_reroute": len(affected_nodes) == 0,
            }

    return {"error": f"Pipe {leak_pipe} not found"}


if __name__ == "__main__":
    from network.graph_builder import create_sample_network, build_graph_from_wntr

    wn = create_sample_network()
    G = build_graph_from_wntr(wn)

    print("=== Critical Pipes ===")
    for pipe in get_critical_pipes(G, 5):
        print(f"  {pipe['link_id']}: centrality={pipe['centrality']}")

    print("\n=== Leak Candidates (anomaly at J10, J15) ===")
    for c in get_leak_candidates(G, ["J10", "J15"])[:5]:
        print(f"  {c['link_id']}: score={c['leak_score']}")
