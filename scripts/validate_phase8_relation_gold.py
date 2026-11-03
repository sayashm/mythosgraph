"""Validate exact source binding of the proposed Phase 8 relation subset."""

import hashlib
import json
from pathlib import Path

from mythosgraph.evaluation.phase8_ground_truth import (
    GROUND_TRUTH_PATH,
    audit_ground_truth,
)
from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH
from mythosgraph.generation.citations import load_passages
from mythosgraph.processing.chunk_pipeline import chunking_input_paths

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/eval/phase8_relation_review_candidate_v1.json"
GOLD = ROOT / "data/eval/phase8_relation_gold_v1.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate() -> tuple[int, int]:
    audit_ground_truth(ROOT)
    candidate = json.loads(CANDIDATE.read_text(encoding="utf-8"))
    if (
        candidate["status"] != "requires_human_relation_review"
        or candidate["question_set_sha256"] != sha256(ROOT / QUESTION_SET_PATH)
        or candidate["ground_truth_sha256"] != sha256(ROOT / GROUND_TRUTH_PATH)
    ):
        raise ValueError("Relation candidate is not bound to frozen questions and gold")
    labels = {
        item["question_id"]: item
        for item in json.loads((ROOT / GROUND_TRUTH_PATH).read_text(encoding="utf-8"))[
            "labels"
        ]
    }
    passages = load_passages(ROOT, chunking_input_paths(ROOT))
    seen = set()
    for item in candidate["relations"]:
        key = (
            item["question_id"],
            item["predicate"],
            item["subject"],
            item["object"],
            item["passage_id"],
        )
        if key in seen or item["predicate"] not in {"PARENT_OF", "SPOUSE_OF"}:
            raise ValueError("Duplicate or unsupported relation target")
        seen.add(key)
        label = labels[item["question_id"]]
        if label["answerability"] != "answerable" or item["passage_id"] not in {
            evidence["passage_id"] for evidence in label["evidence"]
        }:
            raise ValueError("Relation is not bound to reviewed evidence")
        text = passages[item["passage_id"]]["text"]
        quote = item["quote"]
        if (
            text[item["start"] : item["end"]] != quote
            or hashlib.sha256(quote.encode("utf-8")).hexdigest() != item["quote_sha256"]
            or item["subject"].casefold() not in quote.casefold()
            or item["object"].casefold() not in quote.casefold()
        ):
            raise ValueError("Relation quote does not match source or endpoints")
    return len(seen), len({item[0] for item in seen})


def validate_reviewed_gold() -> tuple[int, int]:
    counts = validate()
    candidate = json.loads(CANDIDATE.read_text(encoding="utf-8"))
    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    if (
        gold["relation_gold_version"] != "1.0"
        or gold["status"] != "reviewed"
        or gold["candidate_sha256"] != sha256(CANDIDATE)
        or gold["question_set_sha256"] != candidate["question_set_sha256"]
        or gold["ground_truth_sha256"] != candidate["ground_truth_sha256"]
        or gold["scope"] != candidate["scope"]
        or gold["relations"] != candidate["relations"]
        or not gold.get("reviewer_id")
        or not gold.get("review_date")
        or not gold.get("review_method")
    ):
        raise ValueError(
            "Reviewed relation gold is not bound to the approved candidate"
        )
    return counts


if __name__ == "__main__":
    relations, questions = validate_reviewed_gold()
    print(
        f"Validated reviewed relation gold: {relations} relations on {questions} questions"
    )
