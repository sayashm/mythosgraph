"""Initialize and verify the licensed-source Qdrant index in the portable demo."""

import os
from pathlib import Path

from mythosgraph.demo_runtime import load_demo_corpus
from mythosgraph.retrieval.qdrant_index import (
    audit_index,
    index_chunks,
    index_manifest,
    write_index_manifest,
)
from mythosgraph.retrieval.qdrant_store import (
    collection_spec,
    ensure_collection,
    open_client,
)

ROOT = Path(__file__).resolve().parents[1]


def main():
    chunks, vectors, manifest, _, _ = load_demo_corpus(ROOT, verify_model=True)
    client = open_client(ROOT, os.environ["QDRANT_URL"])
    try:
        spec = collection_spec(dimension=manifest["dimension"])
        ensure_collection(client, spec)
        changes = index_chunks(client, spec, chunks, vectors)
        audit = audit_index(client, spec, chunks, vectors)
        index = index_manifest(client, spec, manifest, audit, changes)
        write_index_manifest(ROOT, index)
        print(f"Demo index ready: {audit['points']} licensed chunks")
    finally:
        client.close()


if __name__ == "__main__":
    main()
