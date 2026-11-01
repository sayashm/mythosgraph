import hashlib
import json
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_SET = PROJECT_ROOT / "data/eval/pilot_questions.json"
PILOT_REVIEW = PROJECT_ROOT / "data/eval/pilot_review.json"
CATEGORIES = {"answerable", "partial", "out_of_scope"}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_pilot_set_has_at_least_twenty_unique_questions_of_each_kind():
    pilot = load(PILOT_SET)
    questions = pilot["questions"]
    counts = Counter(question["category"] for question in questions)

    assert pilot["pilot_set_version"] == "1.0"
    assert len(questions) >= 20
    assert len({question["question_id"] for question in questions}) == len(questions)
    assert set(counts) == CATEGORIES
    assert all(question["question"].strip() for question in questions)
    assert all(
        question["where"]
        for question in questions
        if question["category"] != "out_of_scope"
    )


def test_review_covers_this_pilot_set_with_known_labels():
    pilot = load(PILOT_SET)
    review = load(PILOT_REVIEW)
    sha256 = hashlib.sha256(PILOT_SET.read_bytes()).hexdigest()

    assert review["pilot_set_version"] == pilot["pilot_set_version"]
    assert review["pilot_set_sha256"] == sha256
    assert [item["question_id"] for item in review["reviews"]] == [
        question["question_id"] for question in pilot["questions"]
    ]

    for item in review["reviews"]:
        assert item["verdict"] in review["verdicts"]
        assert item["faithful"] in review["faithfulness"]
        assert all(error["type"] in review["error_types"] for error in item["errors"])
        assert all(error["severity"] in {"minor", "major"} for error in item["errors"])
        if item["verdict"] != "correct" or item["faithful"] == "no":
            assert any(error["severity"] == "major" for error in item["errors"])
