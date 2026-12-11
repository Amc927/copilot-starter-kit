"""CLI local del CSK Context Graph."""

import argparse
import json
import sys
from pathlib import Path

from engine.python_extractor import extract_repository
from engine.import_resolver import resolve_imports
from engine.call_resolver import resolve_calls
from engine.graph_builder import build_graph
from engine.context_query import get_affected_methods


def main() -> int:
    parser = argparse.ArgumentParser(
        description="CSK Context Graph CLI"
    )

    parser.add_argument(
        "command",
        choices=["affected"],
        help="Operación que se desea ejecutar",
    )

    parser.add_argument(
        "--root",
        required=True,
        help="Ruta del repositorio que se analizará",
    )

    parser.add_argument(
        "--target",
        required=True,
        help="Identificador completo del nodo objetivo",
    )

    args = parser.parse_args()

    root = Path(args.root).resolve()

    if not root.is_dir():
        print(
            json.dumps({"error": "Repository not found"}),
            file=sys.stderr,
        )
        return 1

    extraction = extract_repository(root)
    extraction = resolve_imports(extraction)
    extraction = resolve_calls(extraction, root)

    if extraction.get("errors"):
        print(
            json.dumps({
                "error": "Extraction failed",
                "details": extraction["errors"],
            }),
            file=sys.stderr,
        )
        return 1

    graph = build_graph(extraction)

    if args.target not in graph:
        print(
            json.dumps({
                "error": "Target node not found",
                "target": args.target,
            }),
            file=sys.stderr,
        )
        return 1

    if args.command == "affected":
        result = get_affected_methods(
            graph,
            args.target,
        )

        print(
            json.dumps(
                result,
                separators=(",", ":"),
                ensure_ascii=False,
            )
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())