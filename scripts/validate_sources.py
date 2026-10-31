import hashlib
from pathlib import Path

from mythosgraph.ingestion.schema import load_source_manifest

ROOT = Path(__file__).resolve().parents[1]


def hash_file(file_path: Path, algorithm: str) -> str:
    with file_path.open("rb") as file:
        return hashlib.file_digest(file, algorithm).hexdigest()


def main() -> None:
    sources = load_source_manifest(ROOT / "data/sources.json")

    for source in sources.values():
        file_path = ROOT / source.file_path

        if not file_path.is_file():
            raise FileNotFoundError(f"Missing source file: {file_path}")

        actual_hash = hash_file(file_path, "sha256")

        if actual_hash != source.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {source.source_id}: "
                f"expected {source.sha256}, got {actual_hash}"
            )

        if source.upstream_revision_type == "internet_archive_file_sha1":
            actual_upstream_hash = hash_file(file_path, "sha1")

            if actual_upstream_hash != source.upstream_revision:
                raise ValueError(
                    f"Internet Archive SHA-1 mismatch for {source.source_id}: "
                    f"expected {source.upstream_revision}, got {actual_upstream_hash}"
                )

        print(f"PASS {source.source_id} {actual_hash}")

    print(f"Validated {len(sources)} source records and local files")


if __name__ == "__main__":
    main()
