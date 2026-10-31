from pathlib import Path

from mythosgraph.ingestion.validation import sha256_file
from mythosgraph.processing.chunk_pipeline import load_chunking_inputs, write_json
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

ROOT = Path(__file__).resolve().parents[1]
COMPARISON_DIRECTORY = ROOT / "data/chunks/comparison"


def main() -> None:
    config = ChunkingConfig()
    inputs, passages_by_source = load_chunking_inputs(ROOT)
    all_passages = [
        passage for passages in passages_by_source.values() for passage in passages
    ]
    strategy_reports: dict[str, dict] = {}

    for strategy in STRATEGIES:
        source_reports: dict[str, dict] = {}
        all_chunks: list[dict] = []

        for source_id, passages in passages_by_source.items():
            chunks = chunk_passages(passages, strategy, config)
            output_path = COMPARISON_DIRECTORY / strategy / f"{source_id}.json"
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

    report_path = COMPARISON_DIRECTORY / "chunking_comparison_report.json"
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
