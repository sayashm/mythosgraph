"""Retrieve checked Qdrant evidence without generating an answer."""

import argparse
import json
from pathlib import Path

from mythosgraph.hybrid.vector_retrieval import VectorRetriever, retrieve_vector


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--corpus-root", type=Path, required=True)
    parser.add_argument("--url", default="http://localhost:6333")
    parser.add_argument("--device", default="mps")
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--source-id", action="append")
    parser.add_argument("--graph-result", type=Path)
    args = parser.parse_args()
    graph = json.loads(args.graph_result.read_text()) if args.graph_result else None
    retriever = VectorRetriever.from_project(
        args.corpus_root, url=args.url, device=args.device
    )
    try:
        print(
            json.dumps(
                retrieve_vector(
                    args.question,
                    retriever,
                    graph,
                    top_k=args.top_k,
                    source_ids=args.source_id,
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
    finally:
        retriever.close()


if __name__ == "__main__":
    main()
