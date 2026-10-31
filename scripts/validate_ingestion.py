import json
from pathlib import Path

from mythosgraph.ingestion.validation import audit_ingestion_outputs

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    report = audit_ingestion_outputs(ROOT)
    report_path = ROOT / "data/processed/ingestion_validation_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for source in report["sources"]:
        print(f"PASS {source['source_id']}: {source['passage_count']} passages")

    print(
        f"Validated {report['source_count']} sources, "
        f"{report['document_count']} documents, "
        f"{report['passage_count']} passages"
    )
    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
