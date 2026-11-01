"""Task 4.3: create the Qdrant collection for the chunk embeddings.

Uses local on-disk mode (data/qdrant/) unless --url points to a server:

    uv run python scripts/setup_qdrant.py
    uv run python scripts/setup_qdrant.py --url http://localhost:6333
"""

import argparse
from pathlib import Path

from mythosgraph.embeddings.store import DEFAULT_CONFIG, audit_corpus_embeddings
from mythosgraph.retrieval.qdrant_store import (
    collection_spec,
    ensure_collection,
    is_local,
    open_client,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Qdrant server URL; default is local mode")
    parser.add_argument("--recreate", action="store_true")
    args = parser.parse_args()

    manifest = audit_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])
    client = open_client(ROOT, args.url)

    try:
        settings = ensure_collection(client, spec, recreate=args.recreate)
    finally:
        client.close()

    mode = "local" if is_local(client) else args.url
    print(f"Collection {spec.name} ({mode}): {settings}")


if __name__ == "__main__":
    main()
