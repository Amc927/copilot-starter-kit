"""Resolución conservadora de imports para CSK Context Graph.

Primera PoC:
- Resuelve imports absolutos simples entre módulos Python del repositorio.
- Conserva referencias externas o ambiguas sin resolver.
- No ejecuta código del repositorio.
"""

from pathlib import PurePosixPath


def resolve_imports(extraction: dict) -> dict:
    """Resuelve imports internos utilizando los nodos ya extraídos."""

    nodes = extraction.get("nodes", [])
    edges = extraction.get("edges", [])

    file_ids = {
        node["source_file"]: node["id"]
        for node in nodes
        if node.get("type") == "file"
    }

    symbol_ids = {
        (node["source_file"], node["qualified_name"]): node["id"]
        for node in nodes
        if node.get("type") in {"class", "function", "method"}
        and node.get("qualified_name")
    }

    resolved_edges = []

    for edge in edges:
        updated = dict(edge)

        if edge.get("relation") != "imports":
            resolved_edges.append(updated)
            continue

        target = edge.get("target", "")

        if not target.startswith("module:"):
            resolved_edges.append(updated)
            continue

        reference = target.removeprefix("module:")

        if reference.startswith("."):
            resolved_edges.append(updated)
            continue

        module_name, separator, symbol_name = reference.partition(":")

        module_path = PurePosixPath(
            module_name.replace(".", "/") + ".py"
        ).as_posix()

        if separator:
            symbol_id = symbol_ids.get((module_path, symbol_name))

            if symbol_id:
                updated["target"] = symbol_id
                updated["resolved"] = True
                updated["resolution"] = "internal_symbol"

        else:
            file_id = file_ids.get(module_path)

            if file_id:
                updated["target"] = file_id
                updated["resolved"] = True
                updated["resolution"] = "internal_module"

        resolved_edges.append(updated)

    return {
        **extraction,
        "nodes": nodes,
        "edges": resolved_edges,
    }