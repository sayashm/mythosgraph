"""Validate Phase 8 reviewed answers and source-span integrity."""

from pathlib import Path

from mythosgraph.evaluation.phase8_ground_truth import (
    GROUND_TRUTH_PATH,
    audit_ground_truth,
)
from mythosgraph.ingestion.validation import sha256_file

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    counts = audit_ground_truth(ROOT)
    print(f"Validated Phase 8 ground truth: {counts}")
    print(f"SHA-256: {sha256_file(ROOT / GROUND_TRUTH_PATH)}")


if __name__ == "__main__":
    main()
