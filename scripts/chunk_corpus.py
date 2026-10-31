import json
from pathlib import Path

from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
    sha256_file,
)
from mythosgraph.processing.chunk_quality import (
    TINY_CHUNK_WORDS,
    chunk_quality,
    passage_baseline,
    select_chunk_samples,
)
from mythosgraph.processing.chunking import (
    CHUNK_SCHEMA_VERSION,
    STRATEGIES,
    ChunkingConfig,
    chunk_passages,
)
from mythosgraph.processing.pdf_cleaner import FRAZER_SOURCE_ID, HEUMANN_SOURCE_ID

ROOT = Path(__file__).resolve().parents[1]
CLEANED_PDF_SOURCE_IDS = (HEUMANN_SOURCE_ID, FRAZER_SOURCE_ID)
CHUNKS_DIRECTORY = ROOT / "data/chunks"


def write_json(file_path: Path, value: object) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def chunking_inputs() -> dict[str, Path]:
    """Use the cleaned view for PDFs and the canonical output for the rest."""
    cleaning_report = json.loads(
        (ROOT / "data/processed/pdf_cleaning_report.json").read_text(encoding="utf-8")
    )
    cleaned_hashes = {
        source["source_id"]: source["output_sha256"]
        for source in cleaning_report["sources"]
    }
    inputs: dict[str, Path] = {}

    for source_id, output_path in CANONICAL_OUTPUT_FILES.items():
        if source_id not in CLEANED_PDF_SOURCE_IDS:
            inputs[source_id] = ROOT / output_path
            continue

        cleaned_path = ROOT / f"data/processed/cleaned/{source_id}.json"

        if sha256_file(cleaned_path) != cleaned_hashes[source_id]:
            raise ValueError(
                f"Cleaned PDF output is stale for {source_id}; "
                "run scripts/clean_pdf.py first"
            )

        inputs[source_id] = cleaned_path

    return inputs


def main() -> None:
    audit_ingestion_outputs(ROOT)
    config = ChunkingConfig()
    inputs = chunking_inputs()
    passages_by_source = {
        source_id: load_passage_output(path) for source_id, path in inputs.items()
    }
    all_passages = [
        passage for passages in passages_by_source.values() for passage in passages
    ]
    strategy_reports: dict[str, dict] = {}

    for strategy in STRATEGIES:
        source_reports: dict[str, dict] = {}
        all_chunks: list[dict] = []

        for source_id, passages in passages_by_source.items():
            chunks = chunk_passages(passages, strategy, config)
            output_path = CHUNKS_DIRECTORY / strategy / f"{source_id}.json"
            write_json(output_path, chunks)
            all_chunks.extend(chunks)
            source_reports[source_id] = {
                "output_path": str(output_path.relative_to(ROOT)),
                "output_sha256": sha256_file(output_path),
                "metrics": chunk_quality(chunks, passages),
                "samples": select_chunk_samples(chunks, passages),
            }

        totals = chunk_quality(all_chunks, all_passages)
        strategy_reports[strategy] = {"totals": totals, "sources": source_reports}
        print(
            f"{strategy}: {totals['chunks']} chunks, "
            f"median {totals['word_count']['median']} words, "
            f"cut rate {totals['cut_rate']}, "
            f"mixed note/body {totals['mixed_note_body_chunks']}, "
            f"cross-group {totals['cross_group_chunks']}"
        )

    report_path = CHUNKS_DIRECTORY / "chunking_comparison_report.json"
    write_json(
        report_path,
        {
            "chunk_schema_version": CHUNK_SCHEMA_VERSION,
            "config": config.to_record(),
            "tiny_chunk_words": TINY_CHUNK_WORDS,
            "inputs": [
                {
                    "source_id": source_id,
                    "path": str(path.relative_to(ROOT)),
                    "sha256": sha256_file(path),
                    "passages": len(passages_by_source[source_id]),
                }
                for source_id, path in inputs.items()
            ],
            "passage_baseline": {
                "totals": passage_baseline(all_passages),
                "sources": {
                    source_id: passage_baseline(passages)
                    for source_id, passages in passages_by_source.items()
                },
            },
            "strategies": strategy_reports,
        },
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
