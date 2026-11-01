"""Task 4.5: semantic search over the chunk corpus through Qdrant.

docker compose up -d qdrant
HF_HUB_OFFLINE=1 uv run python scripts/search.py "Who killed the Nemean lion?"
HF_HUB_OFFLINE=1 uv run python scripts/search.py "..." --body-only --top-k 3
"""

import argparse
import textwrap
from pathlib import Path

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    load_sentence_transformer,
    query_encoder,
)
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    open_client,
)
from mythosgraph.retrieval.search import DEFAULT_TOP_K, semantic_search

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    parser.add_argument("--source", action="append", help="limit to a source_id")
    parser.add_argument("--body-only", action="store_true")
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL)
    args = parser.parse_args()

    chunks, _, manifest = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    model = load_sentence_transformer(DEFAULT_CONFIG, args.device)
    vector = query_encoder(model, DEFAULT_CONFIG)([args.question])[0]
    client = open_client(ROOT, args.url)

    try:
        results = semantic_search(
            client,
            collection_spec(DEFAULT_CONFIG, manifest["dimension"]),
            {chunk["chunk_id"]: chunk for chunk in chunks},
            vector,
            top_k=args.top_k,
            source_ids=args.source,
            content_kinds=["body"] if args.body_only else None,
        )
    finally:
        client.close()

    for result in results:
        references = ", ".join(result["references"][:3])
        if len(result["references"]) > 3:
            references += ", ..."
        print(
            f"{result['rank']:>2}. {result['score']:.3f}  {result['source_id']} "
            f"[{result['content_kind']}] {references}"
        )
        print(textwrap.indent(textwrap.shorten(result["text"], 300), "    "))


if __name__ == "__main__":
    main()
