"""
Water Network Graph Builder
Converts WNTR WaterNetworkModel into a networkx DiGraph for graph-based ML.
Also builds a realistic sample water distribution network programmatically.
"""

import networkx as nx

try:
    import wntr
except ImportError:
    wntr = None
    print("Warning: wntr not installed. Run: pip install wntr")


def create_sample_network():
    """
    Creates a realistic ~30-node water distribution network programmatically.
    Models a small urban water grid with:
    - 1 reservoir (water source)
    - 1 tank (storage)
    - 30 junction nodes (demand points)
    - ~45 pipes connecting them
    - 1 pump (reservoir → network)
    
    Returns a WNTR WaterNetworkModel.
    """
    if wntr is None:
        raise ImportError("wntr is required. Install with: pip install wntr")

    wn = wntr.network.WaterNetworkModel()

    # ─── Water Source ───────────────────────────────────
    wn.add_reservoir("R1", base_head=100.0, coordinates=(0, 500))

    # ─── Storage Tank ──────────────────────────────────
    wn.add_tank(
        "T1",
        elevation=80.0,
        init_level=5.0,
        min_level=1.0,
        max_level=10.0,
        diameter=15.0,
        coordinates=(1000, 500),
    )

    # ─── Junction Nodes (5x6 grid) ─────────────────────
    junctions = []
    base_demand = 0.005  # m3/s per junction

    for row in range(5):
        for col in range(6):
            name = f"J{row * 6 + col + 1}"
            x = 100 + col * 150
            y = 100 + row * 150
            elevation = 50.0 + row * 2 - col * 0.5  # slight slope
            demand = base_demand * (0.5 + (row + col) * 0.1)

            wn.add_junction(
                name,
                base_demand=demand,
                elevation=elevation,
                coordinates=(x, y),
            )
            junctions.append(name)

    # ─── Main Transmission Pipes ───────────────────────
    pipe_id = 1

    # Reservoir → first row via pump
    wn.add_pipe(f"P{pipe_id}", "R1", "J1", length=200, diameter=0.4, roughness=100)
    pipe_id += 1

    # Grid connections (horizontal)
    for row in range(5):
        for col in range(5):
            n1 = f"J{row * 6 + col + 1}"
            n2 = f"J{row * 6 + col + 2}"
            length = 150 + row * 10
            diameter = 0.3 if row < 2 else 0.2  # larger mains near source

            wn.add_pipe(
                f"P{pipe_id}", n1, n2,
                length=length, diameter=diameter, roughness=100,
            )
            pipe_id += 1

    # Grid connections (vertical)
    for row in range(4):
        for col in range(6):
            n1 = f"J{row * 6 + col + 1}"
            n2 = f"J{(row + 1) * 6 + col + 1}"
            length = 150 + col * 5
            diameter = 0.25 if col < 3 else 0.15

            wn.add_pipe(
                f"P{pipe_id}", n1, n2,
                length=length, diameter=diameter, roughness=100,
            )
            pipe_id += 1

    # Tank connection (from last row center)
    wn.add_pipe(f"P{pipe_id}", "J27", "T1", length=300, diameter=0.3, roughness=100)
    pipe_id += 1

    # Cross-connections (diagonal reinforcements for realism)
    cross_pairs = [("J1", "J8"), ("J6", "J11"), ("J19", "J26"), ("J24", "J29")]
    for n1, n2 in cross_pairs:
        wn.add_pipe(
            f"P{pipe_id}", n1, n2,
            length=200, diameter=0.15, roughness=100,
        )
        pipe_id += 1

    # ─── Pump (Reservoir → Network) ────────────────────
    wn.add_pump("PUMP1", "R1", "J1", pump_type="POWER", pump_parameter=50.0)

    # ─── Time Settings ─────────────────────────────────
    wn.options.time.duration = 48 * 3600   # 48-hour simulation
    wn.options.time.hydraulic_timestep = 3600  # 1-hour steps
    wn.options.time.report_timestep = 3600

    return wn


def build_graph_from_wntr(wn) -> nx.DiGraph:
    """
    Converts a WNTR WaterNetworkModel to a networkx DiGraph.
    
    Node features: type, elevation, base_demand, coordinates
    Edge features: type, length, diameter, roughness
    """
    G = nx.DiGraph()

    # ─── Add junction nodes ────────────────────────────
    for name, node in wn.junctions():
        G.add_node(name, **{
            "node_type": "junction",
            "elevation": node.elevation,
            "base_demand": node.base_demand,
            "coordinates": node.coordinates,
        })

    # ─── Add reservoir nodes ───────────────────────────
    for name, node in wn.reservoirs():
        G.add_node(name, **{
            "node_type": "reservoir",
            "elevation": node.base_head,
            "base_demand": 0,
            "coordinates": node.coordinates,
        })

    # ─── Add tank nodes ────────────────────────────────
    for name, node in wn.tanks():
        G.add_node(name, **{
            "node_type": "tank",
            "elevation": node.elevation,
            "base_demand": 0,
            "coordinates": node.coordinates,
            "init_level": node.init_level,
            "max_level": node.max_level,
        })

    # ─── Add pipe edges ───────────────────────────────
    for name, link in wn.pipes():
        G.add_edge(link.start_node_name, link.end_node_name, **{
            "link_id": name,
            "link_type": "pipe",
            "length": link.length,
            "diameter": link.diameter,
            "roughness": link.roughness,
        })

    # ─── Add pump edges ───────────────────────────────
    for name, link in wn.pumps():
        G.add_edge(link.start_node_name, link.end_node_name, **{
            "link_id": name,
            "link_type": "pump",
            "length": 0,
            "diameter": 0,
            "roughness": 0,
        })

    return G


def get_graph_summary(G: nx.DiGraph) -> dict:
    """Returns a summary of the water network graph."""
    node_types = {}
    for _, data in G.nodes(data=True):
        t = data.get("node_type", "unknown")
        node_types[t] = node_types.get(t, 0) + 1

    edge_types = {}
    for _, _, data in G.edges(data=True):
        t = data.get("link_type", "unknown")
        edge_types[t] = edge_types.get(t, 0) + 1

    return {
        "total_nodes": G.number_of_nodes(),
        "total_edges": G.number_of_edges(),
        "node_types": node_types,
        "edge_types": edge_types,
        "is_connected": nx.is_weakly_connected(G),
    }


def graph_to_serializable(G: nx.DiGraph) -> dict:
    """Converts graph to a JSON-serializable dict for API responses."""
    nodes = []
    for name, data in G.nodes(data=True):
        node = {"id": name, **data}
        if "coordinates" in node and node["coordinates"] is not None:
            node["x"], node["y"] = node["coordinates"]
        node.pop("coordinates", None)
        nodes.append(node)

    edges = []
    for u, v, data in G.edges(data=True):
        edges.append({"source": u, "target": v, **data})

    return {"nodes": nodes, "edges": edges}


if __name__ == "__main__":
    wn = create_sample_network()
    G = build_graph_from_wntr(wn)
    summary = get_graph_summary(G)
    print(f"Network built: {summary}")
