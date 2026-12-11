"""Constructor del grafo para CSK Context Graph."""

import networkx as nx


def build_graph(extraction: dict) -> nx.MultiDiGraph:
    """Construye un grafo dirigido a partir de una extracción AST."""

    graph = nx.MultiDiGraph()

    # Incorporar nodos.
    for node in extraction.get("nodes", []):
        node_id = node.get("id")

        if not node_id:
            continue

        attributes = {
            key: value
            for key, value in node.items()
            if key != "id"
        }

        graph.add_node(node_id, **attributes)

    # Incorporar relaciones.
    for edge in extraction.get("edges", []):
        source = edge.get("source")
        target = edge.get("target")
        relation = edge.get("relation")

        if not source or not target or not relation:
            continue

        # No fabricar nodos para referencias no resueltas.
        if source not in graph or target not in graph:
            continue

        attributes = {
            key: value
            for key, value in edge.items()
            if key not in ("source", "target")
        }

        graph.add_edge(source, target, **attributes)

    return graph