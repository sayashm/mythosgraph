"""Audit the reviewed Phase 8 answer labels against their frozen corpus."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH, load_question_set
from mythosgraph.generation.citations import load_passages
from mythosgraph.processing.chunk_pipeline import chunking_input_paths

GROUND_TRUTH_PATH = Path("data/eval/phase8_ground_truth_v1.json")
GROUND_TRUTH_VERSION = "1.0"
EVIDENCE_PRECISION = {"targeted", "whole_passage"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def validate_ground_truth(
    root: Path,
    gold: dict[str, Any],
    questions: list[dict[str, str]],
    passages: dict[str, Any],
    source_ids: set[str],
) -> dict[str, int]:
    """Validate identities and exact spans, not semantic entailment or absence."""
    if set(gold) != {
        "ground_truth_version",
        "status",
        "question_set_sha256",
        "source_manifest_sha256",
        "canonical_output_sha256",
        "review",
        "labels",
    }:
        raise ValueError("Unexpected ground-truth fields")
    if gold["ground_truth_version"] != GROUND_TRUTH_VERSION:
        raise ValueError("Unsupported ground-truth version")
    if gold["status"] != "reviewed":
        raise ValueError("Ground truth is not reviewed")
    if gold["question_set_sha256"] != _sha256((root / QUESTION_SET_PATH).read_bytes()):
        raise ValueError("Ground truth refers to another question set")
    if gold["source_manifest_sha256"] != _sha256(
        (root / "data/sources.json").read_bytes()
    ):
        raise ValueError("Ground truth refers to another source manifest")
    review = gold["review"]
    if not isinstance(review, dict) or not review.get("reviewer_id"):
        raise ValueError("Human reviewer provenance is missing")
    if review.get("human_answers_count") != len(questions):
        raise ValueError("Human answer count does not match the question set")
    if review.get("source_corrections_accepted_in_chat") is not True:
        raise ValueError("Source corrections have not been accepted")
    if not re.fullmatch(r"[0-9a-f]{64}", review.get("human_submission_sha256", "")):
        raise ValueError("Human submission digest is invalid")

    labels = gold["labels"]
    if not isinstance(labels, list) or len(labels) != len(questions):
        raise ValueError("Ground truth must cover every question")
    counts: Counter[str] = Counter()
    passage_counts = Counter(passage["source_id"] for passage in passages.values())
    for question, label in zip(questions, labels, strict=True):
        if not isinstance(label, dict) or set(label) != {
            "question_id",
            "category",
            "answerability",
            "answer",
            "abstention_reason",
            "evidence",
            "absence_scope_source_ids",
            "absence_screened_passages",
            "scoring_note",
        }:
            raise ValueError("Unexpected ground-truth label fields")
        if (
            label["question_id"] != question["question_id"]
            or label["category"] != question["category"]
        ):
            raise ValueError("Ground-truth label order or category changed")
        answerability = label["answerability"]
        if answerability not in {"answerable", "unanswerable"}:
            raise ValueError(f"Unknown answerability: {label['question_id']}")
        if label["scoring_note"] is not None and (
            not isinstance(label["scoring_note"], str)
            or not label["scoring_note"].strip()
        ):
            raise ValueError(f"Invalid scoring note: {label['question_id']}")
        counts[answerability] += 1
        if answerability == "answerable":
            if (
                not isinstance(label["answer"], str)
                or not label["answer"].strip()
                or label["abstention_reason"] is not None
                or not label["evidence"]
                or label["absence_scope_source_ids"]
                or label["absence_screened_passages"] is not None
            ):
                raise ValueError(f"Invalid answerable label: {label['question_id']}")
            for evidence in label["evidence"]:
                if set(evidence) != {
                    "passage_id",
                    "start",
                    "end",
                    "quote_sha256",
                    "precision",
                }:
                    raise ValueError(f"Invalid evidence fields: {label['question_id']}")
                passage = passages.get(evidence["passage_id"])
                if passage is None:
                    raise ValueError(
                        f"Missing evidence passage: {label['question_id']}"
                    )
                start, end = evidence["start"], evidence["end"]
                text = passage["text"]
                if not isinstance(start, int) or not isinstance(end, int):
                    raise ValueError(
                        f"Invalid evidence offsets: {label['question_id']}"
                    )
                if not 0 <= start < end <= len(text):
                    raise ValueError(
                        f"Evidence outside passage: {label['question_id']}"
                    )
                if _sha256(text[start:end].encode("utf-8")) != evidence["quote_sha256"]:
                    raise ValueError(f"Evidence quote changed: {label['question_id']}")
                if evidence["precision"] not in EVIDENCE_PRECISION:
                    raise ValueError(
                        f"Invalid evidence precision: {label['question_id']}"
                    )
                if evidence["precision"] == "whole_passage" and (
                    start != 0 or end != len(text)
                ):
                    raise ValueError(f"Not a whole passage: {label['question_id']}")
        else:
            scope = label["absence_scope_source_ids"]
            if (
                label["answer"] is not None
                or not isinstance(label["abstention_reason"], str)
                or not label["abstention_reason"].strip()
                or label["evidence"]
                or not isinstance(scope, list)
                or not scope
                or len(scope) != len(set(scope))
                or any(source_id not in source_ids for source_id in scope)
                or not isinstance(label["absence_screened_passages"], int)
                or label["absence_screened_passages"] < 1
            ):
                raise ValueError(f"Invalid abstention label: {label['question_id']}")
            if label["absence_screened_passages"] != sum(
                passage_counts[source_id] for source_id in scope
            ):
                raise ValueError(f"Absence scope count changed: {label['question_id']}")
    return dict(sorted(counts.items()))


def audit_ground_truth(root: Path) -> dict[str, int]:
    question_set, _ = load_question_set(root)
    gold = json.loads((root / GROUND_TRUTH_PATH).read_text(encoding="utf-8"))
    paths = chunking_input_paths(root)
    if set(gold["canonical_output_sha256"]) != set(paths):
        raise ValueError("Gold does not pin all six canonical outputs")
    for source_id, path in paths.items():
        if gold["canonical_output_sha256"][source_id] != _sha256(path.read_bytes()):
            raise ValueError(f"Canonical output changed: {source_id}")
    passages = load_passages(root, paths)
    return validate_ground_truth(
        root, gold, question_set["questions"], passages, set(paths)
    )
