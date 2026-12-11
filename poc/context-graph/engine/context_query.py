"""Consultas compactas para CSK Context Graph."""

import networkx as nx


def get_affected_methods(
    graph: nx.MultiDiGraph,
    target_id: str,
) -> list[dict]:
    """Devuelve métodos que llaman directa o indirectamente al objetivo."""

    if target_id not in graph:
        return []

    # Grafo compuesto exclusivamente por llamadas.
    calls = nx.DiGraph()

    for source, target, data in graph.edges(data=True):
        if data.get("relation") == "calls":
            calls.add_edge(source, target)

    if target_id not in calls:
        return []

    affected = []

    for node_id in nx.ancestors(calls, target_id):
        node = graph.nodes[node_id]

        affected.append({
            "id": node_id,
            "method": node.get("qualified_name"),
            "file": node.get("source_file"),
            "line": node.get("line"),
            "distance": nx.shortest_path_length(
                calls,
                node_id,
                target_id,
            ),
        })

    return sorted(
        affected,
        key=lambda item: (
            item["distance"],
            item["file"] or "",
            item["method"] or "",
        ),
    )