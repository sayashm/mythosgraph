import argparse
from pathlib import Path

from mythosgraph.embeddings.store import DEFAULT_CONFIG, load_corpus_embeddings
from mythosgraph.retrieval.qdrant_index import audit_index, check_index_manifest
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    check_collection,
    client_mode,
    collection_spec,
    open_client,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL, help="Qdrant server URL")
    parser.add_argument(
        "--local", action="store_true", help="use local on-disk mode instead"
    )
    args = parser.parse_args()

    chunks, vectors, embedding_manifest = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    spec = collection_spec(DEFAULT_CONFIG, embedding_manifest["dimension"])
    client = open_client(ROOT, None if args.local else args.url)
    check_index_manifest(ROOT, spec, embedding_manifest, client_mode(client))

    try:
        check_collection(client, spec)
        audit = audit_index(client, spec, chunks, vectors)
    finally:
        client.close()

    print(
        f"PASS {spec.name} ({client_mode(client)}): {audit['points']} points, "
        f"{audit['unique_chunk_ids']} unique chunks, payloads current, "
        f"max vector error {audit['max_vector_error']:.2e}"
    )


if __name__ == "__main__":
    main()
