from pathlib import Path

from mythosgraph.processing.chunk_pipeline import MANIFEST_PATH, build_chunk_corpus

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    manifest = build_chunk_corpus(ROOT)

    for output in manifest["outputs"]:
        kinds = ", ".join(
            f"{count} {kind}" for kind, count in output["content_kind_counts"].items()
        )
        print(f"{output['source_id']}: {output['chunks']} chunks ({kinds})")

    print(
        f"Wrote {manifest['chunk_count']} {manifest['strategy']} chunks; "
        f"manifest {ROOT / MANIFEST_PATH}"
    )


if __name__ == "__main__":
    main()
