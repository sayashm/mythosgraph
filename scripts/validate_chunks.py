from pathlib import Path

from mythosgraph.processing.chunk_pipeline import audit_chunk_corpus, write_json

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    report = audit_chunk_corpus(ROOT)
    report_path = ROOT / "data/chunks/chunk_validation_report.json"
    write_json(report_path, report)

    for source in report["sources"]:
        metrics = source["metrics"]
        print(
            f"PASS {source['source_id']}: {metrics['chunks']} chunks, "
            f"cut rate {metrics['cut_rate']} "
            f"(passages {source['passage_baseline']['cut_rate']})"
        )

    totals = report["totals"]
    print(
        f"Validated {report['source_count']} sources, {report['chunk_count']} chunks; "
        f"mixed note/body {totals['mixed_note_body_chunks']}, "
        f"cross-group {totals['cross_group_chunks']}, "
        f"cut rate {totals['cut_rate']}"
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
