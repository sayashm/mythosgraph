import hashlib
import json
from pathlib import Path

from mythosgraph.ingestion.schema import SCHEMA_VERSION, load_source_manifest
from mythosgraph.ingestion.txt_ingestor import ingest_theogony_txt

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = "hesiod_evelyn_white_1914"


def sha256_file(file_path: Path) -> str:
    with file_path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(file_path: Path, value: object) -> None:
    file_path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main() -> None:
    sources = load_source_manifest(ROOT / "data/sources.json")
    source = sources[SOURCE_ID]
    input_path = ROOT / source.file_path
    actual_sha256 = sha256_file(input_path)

    if actual_sha256 != source.sha256:
        raise ValueError(
            f"SHA-256 mismatch for {SOURCE_ID}: "
            f"expected {source.sha256}, got {actual_sha256}"
        )

    result = ingest_theogony_txt(input_path, source)
    output_directory = ROOT / "data/processed"
    output_directory.mkdir(parents=True, exist_ok=True)
    output_path = output_directory / f"{SOURCE_ID}.json"
    report_path = output_directory / "txt_ingestion_report.json"

    write_json(output_path, result.passages)
    write_json(
        report_path,
        {
            "schema_version": SCHEMA_VERSION,
            "source_id": SOURCE_ID,
            "input_path": source.file_path,
            "output_path": str(output_path.relative_to(ROOT)),
            "sha256": actual_sha256,
            "target_work": result.target_work,
            "body_passages": result.body_passages,
            "footnote_passages": result.footnote_passages,
            "total_passages": len(result.passages),
            "referenced_note_ids": result.referenced_note_ids,
        },
    )

    print(
        f"{SOURCE_ID}: {len(result.passages)} passages "
        f"({result.body_passages} body, "
        f"{result.footnote_passages} footnotes)"
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
