"""Task 4.4: index the chunk embeddings into the Qdrant collection.

Upserts one point per chunk (stable IDs), deletes points of removed chunks,
then audits count, IDs, payloads and vectors. Start the server first:

    docker compose up -d qdrant
    uv run python scripts/index_qdrant.py            # --local for on-disk mode
"""

import argparse
import time
from pathlib import Path

from mythosgraph.embeddings.store import DEFAULT_CONFIG, load_corpus_embeddings
from mythosgraph.retrieval.qdrant_index import (
    audit_index,
    index_chunks,
    index_manifest,
    write_index_manifest,
)
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    ensure_collection,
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

    chunks, vectors, embedding_manifest = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    spec = collection_spec(DEFAULT_CONFIG, embedding_manifest["dimension"])
    client = open_client(ROOT, None if args.local else args.url)

    try:
        ensure_collection(client, spec, recreate=args.recreate)
        started = time.perf_counter()
        changes = index_chunks(client, spec, chunks, vectors)
        changes["index_seconds"] = round(time.perf_counter() - started, 2)
        audit = audit_index(client, spec, chunks, vectors)
        manifest = index_manifest(client, spec, embedding_manifest, audit, changes)
    finally:
        client.close()

    manifest_path = write_index_manifest(ROOT, manifest)
    print(
        f"Indexed {audit['points']} points into {spec.name} ({manifest['mode']}): "
        f"{changes['upserted']} upserted, {changes['deleted']} stale deleted, "
        f"{changes['index_seconds']} s; max vector error {audit['max_vector_error']:.2e}"
    )
    print(f"Saved {manifest_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
