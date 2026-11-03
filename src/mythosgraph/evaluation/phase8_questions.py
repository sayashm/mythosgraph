"""Validate the frozen, unlabelled Phase 8 question set."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

QUESTION_SET_PATH = Path("data/eval/phase8_questions_v1.json")
QUESTION_SET_VERSION = "1.0"
CATEGORY_PREFIXES = {
    "simple": "s",
    "multi_hop": "m",
    "alternative_accounts": "c",
    "unanswerable": "u",
}
MIN_QUESTIONS = 50
MIN_PER_CATEGORY = 10


def _normalized_question(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def validate_question_set(
    question_set: dict[str, Any], source_manifest_bytes: bytes
) -> dict[str, int]:
    """Check benchmark identity and design balance, without asserting truth."""
    if not isinstance(question_set, dict) or set(question_set) != {
        "question_set_version",
        "source_manifest_sha256",
        "ground_truth_status",
        "description",
        "questions",
    }:
        raise ValueError("Unexpected Phase 8 question-set fields")
    if question_set["question_set_version"] != QUESTION_SET_VERSION:
        raise ValueError("Unsupported Phase 8 question-set version")
    if question_set["ground_truth_status"] != "pending_independent_human_review":
        raise ValueError("Task 8.1 must not claim reviewed ground truth")
    source_hash = hashlib.sha256(source_manifest_bytes).hexdigest()
    if question_set["source_manifest_sha256"] != source_hash:
        raise ValueError("Question set is bound to a different source manifest")
    if (
        not isinstance(question_set["description"], str)
        or not question_set["description"].strip()
    ):
        raise ValueError("Question-set description is missing")

    questions = question_set["questions"]
    if not isinstance(questions, list) or len(questions) < MIN_QUESTIONS:
        raise ValueError(f"Phase 8 needs at least {MIN_QUESTIONS} questions")

    counts: Counter[str] = Counter()
    seen_ids: set[str] = set()
    seen_text: set[str] = set()
    for item in questions:
        if not isinstance(item, dict) or set(item) != {
            "question_id",
            "category",
            "question",
        }:
            raise ValueError("Question fields must exclude answers and evidence")
        question_id = item["question_id"]
        category = item["category"]
        question = item["question"]
        if not isinstance(category, str) or category not in CATEGORY_PREFIXES:
            raise ValueError(f"Unknown category: {category}")
        if not isinstance(question_id, str) or not re.fullmatch(
            rf"{CATEGORY_PREFIXES[category]}\d{{2}}", question_id
        ):
            raise ValueError(f"Invalid question ID for {category}: {question_id}")
        if question_id in seen_ids:
            raise ValueError(f"Duplicate question ID: {question_id}")
        if (
            not isinstance(question, str)
            or not 15 <= len(question) <= 300
            or not question.endswith("?")
        ):
            raise ValueError(f"Invalid question text: {question_id}")
        normalized = _normalized_question(question)
        if normalized in seen_text:
            raise ValueError(f"Duplicate question text: {question_id}")
        seen_ids.add(question_id)
        seen_text.add(normalized)
        counts[category] += 1

    if any(counts[category] < MIN_PER_CATEGORY for category in CATEGORY_PREFIXES):
        raise ValueError("Question categories are not sufficiently represented")
    return dict(sorted(counts.items()))


def load_question_set(root: Path) -> tuple[dict[str, Any], dict[str, int]]:
    question_set = json.loads((root / QUESTION_SET_PATH).read_text(encoding="utf-8"))
    counts = validate_question_set(
        question_set, (root / "data/sources.json").read_bytes()
    )
    return question_set, counts
