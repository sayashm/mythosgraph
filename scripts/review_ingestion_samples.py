import json
from pathlib import Path

from mythosgraph.ingestion.review import build_ingestion_sample_review

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    report = build_ingestion_sample_review(ROOT)
    report_path = ROOT / "data/processed/ingestion_sample_review.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for source in report["sources"]:
        labels = ", ".join(sample["label"] for sample in source["samples"])
        print(f"REVIEW {source['source_id']}: {labels}")

    print(f"Saved review to {report_path}")


if __name__ == "__main__":
    main()
