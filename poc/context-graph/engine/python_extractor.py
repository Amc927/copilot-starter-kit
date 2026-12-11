"""Extractor AST de Python para CSK Context Graph.

Primera PoC:
- Extrae archivos, clases, funciones, métodos e imports.
- Conserva ubicaciones originales.
- Genera identificadores estables relativos al repositorio.
- No ejecuta el código analizado.
- No inventa relaciones entre símbolos.
"""

import ast
import json
from pathlib import Path


def extract_python_file(file_path: Path, root: Path) -> dict:
    """Extrae la estructura de un archivo Python."""

    file_path = file_path.resolve()
    root = root.resolve()

    if not file_path.is_relative_to(root):
        raise ValueError("El archivo está fuera del repositorio autorizado.")

    relative_path = file_path.relative_to(root).as_posix()

    source = file_path.read_text(encoding="utf-8-sig")
    tree = ast.parse(source, filename=relative_path)

    nodes = []
    edges = []

    file_id = f"file:{relative_path}"

    nodes.append({
        "id": file_id,
        "type": "file",
        "name": file_path.name,
        "source_file": relative_path,
        "line": 1,
    })

    def add_symbol(
        name: str,
        symbol_type: str,
        line: int,
        parent_id: str,
        qualified_name: str,
    ) -> str:
        symbol_id = f"symbol:{relative_path}:{qualified_name}"

        nodes.append({
            "id": symbol_id,
            "type": symbol_type,
            "name": name,
            "qualified_name": qualified_name,
            "source_file": relative_path,
            "line": line,
        })

        edges.append({
            "source": parent_id,
            "target": symbol_id,
            "relation": "contains",
            "confidence": "EXTRACTED",
            "source_file": relative_path,
            "line": line,
        })

        return symbol_id

    def visit_body(
        statements: list,
        parent_id: str,
        scope: str = "",
        parent_type: str = "file",
    ) -> None:

        for node in statements:

            if isinstance(node, ast.ClassDef):
                qualified_name = (
                    f"{scope}.{node.name}"
                    if scope
                    else node.name
                )

                class_id = add_symbol(
                    node.name,
                    "class",
                    node.lineno,
                    parent_id,
                    qualified_name,
                )

                visit_body(
                    node.body,
                    class_id,
                    qualified_name,
                    "class",
                )

            elif isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef),
            ):
                qualified_name = (
                    f"{scope}.{node.name}"
                    if scope
                    else node.name
                )

                symbol_type = (
                    "method"
                    if parent_type == "class"
                    else "function"
                )

                function_id = add_symbol(
                    node.name,
                    symbol_type,
                    node.lineno,
                    parent_id,
                    qualified_name,
                )

                visit_body(
                    node.body,
                    function_id,
                    qualified_name,
                    "function",
                )

            elif isinstance(node, ast.Import):

                for alias in node.names:
                    edges.append({
                        "source": parent_id,
                        "target": f"module:{alias.name}",
                        "relation": "imports",
                        "confidence": "EXTRACTED",
                        "source_file": relative_path,
                        "line": node.lineno,
                        "resolved": False,
                    })

            elif isinstance(node, ast.ImportFrom):

                module_name = "." * node.level + (node.module or "")

                for alias in node.names:
                    edges.append({
                        "source": parent_id,
                        "target": f"module:{module_name}:{alias.name}",
                        "relation": "imports",
                        "confidence": "EXTRACTED",
                        "source_file": relative_path,
                        "line": node.lineno,
                        "resolved": False,
                    })

    visit_body(tree.body, file_id)

    return {
        "source_file": relative_path,
        "nodes": nodes,
        "edges": edges,
    }


def extract_repository(root: Path) -> dict:
    """Analiza los archivos Python de un repositorio."""

    root = root.resolve()

    if not root.is_dir():
        raise ValueError("La ruta indicada no es un directorio.")

    all_nodes = []
    all_edges = []
    errors = []

    excluded_directories = {
        ".venv",
        "venv",
        "__pycache__",
        ".git",
        "node_modules",
    }

    for path in sorted(root.rglob("*.py")):

        relative_parts = path.relative_to(root).parts

        if any(
            part in excluded_directories
            for part in relative_parts[:-1]
        ):
            continue

        try:
            result = extract_python_file(path, root)

            all_nodes.extend(result["nodes"])
            all_edges.extend(result["edges"])

        except (SyntaxError, UnicodeError, OSError, ValueError) as exc:
            errors.append({
                "file": path.relative_to(root).as_posix(),
                "error": str(exc),
            })

    return {
        "nodes": all_nodes,
        "edges": all_edges,
        "errors": errors,
    }


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(
        description="CSK Context Graph - Python AST Extractor"
    )

    parser.add_argument(
        "repository",
        type=Path,
        help="Directorio que se analizará",
    )

    args = parser.parse_args()

    result = extract_repository(args.repository)

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        )
    )