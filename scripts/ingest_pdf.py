import hashlib
import json
from pathlib import Path

from mythosgraph.ingestion.pdf_ingestor import ingest_pdf
from mythosgraph.ingestion.schema import SCHEMA_VERSION, load_source_manifest

ROOT = Path(__file__).resolve().parents[1]

PDF_SOURCE_IDS = (
    "hesiod_theogony_heumann_2021_pdf",
    "pseudo_apollodorus_library_frazer_1921_vol1_pdf",
)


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
    output_directory = ROOT / "data/processed"
    output_directory.mkdir(parents=True, exist_ok=True)
    report_sources: list[dict] = []

    for source_id in PDF_SOURCE_IDS:
        source = sources[source_id]
        input_path = ROOT / source.file_path
        actual_sha256 = sha256_file(input_path)

        if actual_sha256 != source.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {source_id}: "
                f"expected {source.sha256}, got {actual_sha256}"
            )

        result = ingest_pdf(input_path, source)
        output_path = output_directory / f"{source_id}.json"
        write_json(output_path, result.passages)

        footnote_passages = sum(
            passage["section"] == "footnotes" for passage in result.passages
        )
        body_passages = len(result.passages) - footnote_passages

        report_sources.append(
            {
                "source_id": source_id,
                "input_path": source.file_path,
                "output_path": str(output_path.relative_to(ROOT)),
                "sha256": actual_sha256,
                "total_pages": result.total_pages,
                "blank_pages": result.blank_pages,
                "contentless_pages": result.contentless_pages,
                "body_passages": body_passages,
                "footnote_passages": footnote_passages,
                "total_passages": len(result.passages),
            }
        )

        print(
            f"{source_id}: {len(result.passages)} passages, "
            f"{result.total_pages} pages, "
            f"{len(result.blank_pages)} blank pages"
        )

    report_path = output_directory / "pdf_ingestion_report.json"
    write_json(
        report_path,
        {
            "schema_version": SCHEMA_VERSION,
            "sources": report_sources,
        },
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
