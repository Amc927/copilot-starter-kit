"""Resolución conservadora de llamadas Python para CSK Context Graph.

Primera PoC:
- Identifica llamadas self.metodo() dentro de una clase.
- Comprueba que el método destino está declarado en esa clase.
- Conserva archivo y línea de la llamada.
- No ejecuta el código analizado.
- No resuelve llamadas dinámicas ni métodos heredados.
"""

import ast
from pathlib import Path


def resolve_calls(extraction: dict, root: Path) -> dict:
    """Añade relaciones calls verificables mediante AST."""

    root = root.resolve()

    nodes = extraction.get("nodes", [])
    edges = list(extraction.get("edges", []))
    errors = list(extraction.get("errors", []))

    # Índice de métodos realmente extraídos.
    methods = {
        (node["source_file"], node["qualified_name"]): node["id"]
        for node in nodes
        if node.get("type") == "method"
        and node.get("qualified_name")
    }

    seen = {
        (
            edge.get("source"),
            edge.get("target"),
            edge.get("relation"),
            edge.get("line"),
        )
        for edge in edges
    }

    source_files = sorted({
        node["source_file"]
        for node in nodes
        if node.get("type") == "file"
    })

    for source_file in source_files:

        path = (root / source_file).resolve()

        if not path.is_relative_to(root):
            errors.append({
                "file": source_file,
                "error": "Archivo fuera del repositorio autorizado.",
            })
            continue

        try:
            source = path.read_text(encoding="utf-8-sig")
            tree = ast.parse(source, filename=source_file)

        except (OSError, UnicodeError, SyntaxError) as exc:
            errors.append({
                "file": source_file,
                "error": str(exc),
            })
            continue

        class CallVisitor(ast.NodeVisitor):
            """Analiza llamadas dentro de los métodos de una clase."""

            def __init__(self):
                self.class_stack = []
                self.function_stack = []

            def visit_ClassDef(self, node):
                self.class_stack.append(node.name)
                self.generic_visit(node)
                self.class_stack.pop()

            def visit_FunctionDef(self, node):
                self._visit_function(node)

            def visit_AsyncFunctionDef(self, node):
                self._visit_function(node)

            def _visit_function(self, node):
                self.function_stack.append(node.name)
                self.generic_visit(node)
                self.function_stack.pop()

            def visit_Call(self, node):

                if not self.class_stack or not self.function_stack:
                    self.generic_visit(node)
                    return

                func = node.func

                # Primera PoC: únicamente self.metodo().
                if not (
                    isinstance(func, ast.Attribute)
                    and isinstance(func.value, ast.Name)
                    and func.value.id == "self"
                ):
                    self.generic_visit(node)
                    return

                class_name = ".".join(self.class_stack)
                caller_name = ".".join(
                    [class_name, *self.function_stack]
                )

                target_name = f"{class_name}.{func.attr}"

                caller_id = methods.get(
                    (source_file, caller_name)
                )

                target_id = methods.get(
                    (source_file, target_name)
                )

                if caller_id and target_id:

                    key = (
                        caller_id,
                        target_id,
                        "calls",
                        node.lineno,
                    )

                    if key not in seen:
                        seen.add(key)

                        edges.append({
                            "source": caller_id,
                            "target": target_id,
                            "relation": "calls",
                            "confidence": "EXTRACTED",
                            "source_file": source_file,
                            "line": node.lineno,
                        })

                self.generic_visit(node)

        CallVisitor().visit(tree)

    return {
        **extraction,
        "nodes": nodes,
        "edges": edges,
        "errors": errors,
    }