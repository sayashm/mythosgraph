"""Validate the frozen Phase 8 question set without running any baseline."""

import hashlib
from pathlib import Path

from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH, load_question_set

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    question_set, counts = load_question_set(ROOT)
    digest = hashlib.sha256((ROOT / QUESTION_SET_PATH).read_bytes()).hexdigest()
    print(f"Validated {len(question_set['questions'])} questions: {counts}")
    print(f"Question-set SHA-256: {digest}")
    print(f"Ground truth: {question_set['ground_truth_status']}")


if __name__ == "__main__":
    main()
