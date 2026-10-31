import json
from collections import Counter
from pathlib import Path

from mythosgraph.ingestion.pdf_ingestor import ingest_pdf
from mythosgraph.ingestion.schema import SCHEMA_VERSION, load_source_manifest
from mythosgraph.ingestion.validation import load_passage_output, sha256_file
from mythosgraph.processing.pdf_cleaner import (
    FRAZER_SOURCE_ID,
    HEUMANN_SOURCE_ID,
    clean_pdf_passages,
)

ROOT = Path(__file__).resolve().parents[1]
PDF_SOURCE_IDS = (HEUMANN_SOURCE_ID, FRAZER_SOURCE_ID)


def write_json(file_path: Path, value: object) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _counts(values: list[str]) -> dict[str, int]:
    counts = Counter(values)
    return {key: counts[key] for key in sorted(counts)}


def _before_after_samples(
    original_passages: list[dict],
    cleaned_passages: list[dict],
    *,
    limit: int = 3,
) -> list[dict]:
    originals = {
        passage["passage_id"]: passage["text"] for passage in original_passages
    }
    samples: list[dict] = []

    for passage in cleaned_passages:
        before = originals[passage["passage_id"]]
        after = passage["text"]

        if before == after:
            continue

        samples.append(
            {
                "passage_id": passage["passage_id"],
                "page": passage["page"],
                "before_excerpt": before[:500],
                "after_excerpt": after[:500],
            }
        )

        if len(samples) == limit:
            break

    return samples


def main() -> None:
    sources = load_source_manifest(ROOT / "data/sources.json")
    cleaned_directory = ROOT / "data/processed/cleaned"
    report_sources: list[dict] = []

    for source_id in PDF_SOURCE_IDS:
        source = sources[source_id]
        source_path = ROOT / source.file_path

        if sha256_file(source_path) != source.sha256:
            raise ValueError(f"SHA-256 mismatch for {source_id}")

        canonical_path = ROOT / f"data/processed/{source_id}.json"
        canonical_passages = load_passage_output(canonical_path)
        ingestion = ingest_pdf(source_path, source)

        if ingestion.passages != canonical_passages:
            raise ValueError(
                f"Canonical PDF output is stale for {source_id}; "
                "run scripts/ingest_pdf.py first"
            )

        result = clean_pdf_passages(
            canonical_passages,
            source_id=source_id,
            total_pages=ingestion.total_pages,
            blank_pages=ingestion.blank_pages,
            contentless_pages=ingestion.contentless_pages,
        )
        output_path = cleaned_directory / f"{source_id}.json"
        write_json(output_path, result.passages)

        decisions = [decision.to_record() for decision in result.page_decisions]
        exclusions = [excluded.to_record() for excluded in result.excluded_passages]
        footnotes = sum(
            passage["section"] == "footnotes" for passage in result.passages
        )

        report_sources.append(
            {
                "source_id": source_id,
                "input_path": str(canonical_path.relative_to(ROOT)),
                "input_sha256": sha256_file(canonical_path),
                "output_path": str(output_path.relative_to(ROOT)),
                "output_sha256": sha256_file(output_path),
                "before_passages": len(canonical_passages),
                "after_passages": len(result.passages),
                "body_passages": len(result.passages) - footnotes,
                "footnote_passages": footnotes,
                "changed_text_passages": result.changed_text_passages,
                "page_action_counts": _counts(
                    [str(decision["action"]) for decision in decisions]
                ),
                "content_class_counts": _counts(
                    [str(decision["content_class"]) for decision in decisions]
                ),
                "excluded_passage_reason_counts": _counts(
                    [str(excluded["reason"]) for excluded in exclusions]
                ),
                "before_after_samples": _before_after_samples(
                    canonical_passages,
                    result.passages,
                ),
                "page_decisions": decisions,
                "excluded_passages": exclusions,
            }
        )

        print(
            f"{source_id}: {len(canonical_passages)} -> "
            f"{len(result.passages)} passages "
            f"({len(result.excluded_passages)} excluded with reasons)"
        )

    report_path = ROOT / "data/processed/pdf_cleaning_report.json"
    write_json(
        report_path,
        {
            "schema_version": SCHEMA_VERSION,
            "policy_version": "1.0",
            "policy": (
                "Retain the English primary text and footnotes attached to retained "
                "pages; record every excluded page and passage with a reason."
            ),
            "sources": report_sources,
        },
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
