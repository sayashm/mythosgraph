"""Task 4.3: create the Qdrant collection for the chunk embeddings.

Uses the Docker server from docker-compose.yml by default; --local uses
on-disk mode in data/qdrant/ instead:

    docker compose up -d qdrant
    uv run python scripts/setup_qdrant.py
"""

import argparse
from pathlib import Path

from mythosgraph.embeddings.store import DEFAULT_CONFIG, audit_corpus_embeddings
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    ensure_collection,
    is_local,
    open_client,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL, help="Qdrant server URL")
    parser.add_argument(
        "--local", action="store_true", help="use local on-disk mode instead"
    )
    parser.add_argument("--recreate", action="store_true")
    args = parser.parse_args()

    manifest = audit_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])
    client = open_client(ROOT, None if args.local else args.url)

    try:
        settings = ensure_collection(client, spec, recreate=args.recreate)
    finally:
        client.close()

    mode = "local" if is_local(client) else args.url
    print(f"Collection {spec.name} ({mode}): {settings}")


if __name__ == "__main__":
    main()
