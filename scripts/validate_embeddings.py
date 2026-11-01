from pathlib import Path

from mythosgraph.embeddings.store import DEFAULT_CONFIG, audit_corpus_embeddings

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    manifest = audit_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    print(
        f"PASS {manifest['chunk_count']} vectors, dimension {manifest['dimension']}, "
        f"{manifest['dtype']}, cache key {manifest['cache_key']}, "
        f"matches chunk manifest {manifest['chunk_manifest_sha256'][:12]}"
    )


if __name__ == "__main__":
    main()
