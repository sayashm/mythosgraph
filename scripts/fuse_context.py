"""Fuse saved retrieval results without database or model calls."""

import argparse
import json
from pathlib import Path

from mythosgraph.hybrid.context_fusion import fuse_context


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--graph-result", type=Path)
    parser.add_argument("--vector-result", type=Path)
    parser.add_argument("--max-chars", type=int, default=12000)
    parser.add_argument("--max-items", type=int, default=12)
    args = parser.parse_args()
    graph = (
        json.loads(args.graph_result.read_text(encoding="utf-8"))
        if args.graph_result
        else None
    )
    vector = (
        json.loads(args.vector_result.read_text(encoding="utf-8"))
        if args.vector_result
        else None
    )
    print(
        json.dumps(
            fuse_context(
                args.question,
                graph,
                vector,
                max_chars=args.max_chars,
                max_items=args.max_items,
            ),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
