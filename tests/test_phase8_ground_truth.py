import copy
import hashlib
import json
from pathlib import Path

import pytest

from mythosgraph.evaluation.phase8_ground_truth import (
    GROUND_TRUTH_PATH,
    audit_ground_truth,
    validate_ground_truth,
)
from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH

ROOT = Path(__file__).resolve().parents[1]


def synthetic_gold():
    questions = [
        {"question_id": "s01", "category": "simple"},
        {"question_id": "u01", "category": "unanswerable"},
    ]
    text = "Rhea bore Zeus."
    gold = {
        "ground_truth_version": "1.0",
        "status": "reviewed",
        "question_set_sha256": hashlib.sha256(
            (ROOT / QUESTION_SET_PATH).read_bytes()
        ).hexdigest(),
        "source_manifest_sha256": hashlib.sha256(
            (ROOT / "data/sources.json").read_bytes()
        ).hexdigest(),
        "canonical_output_sha256": {},
        "review": {
            "reviewer_id": "test_user",
            "human_answers_count": 2,
            "source_corrections_accepted_in_chat": True,
            "human_submission_sha256": "0" * 64,
        },
        "labels": [
            {
                "question_id": "s01",
                "category": "simple",
                "answerability": "answerable",
                "answer": "Rhea.",
                "abstention_reason": None,
                "evidence": [
                    {
                        "passage_id": "source:1",
                        "start": 0,
                        "end": len(text),
                        "quote_sha256": hashlib.sha256(text.encode()).hexdigest(),
                        "precision": "whole_passage",
                    }
                ],
                "absence_scope_source_ids": [],
                "absence_screened_passages": None,
                "scoring_note": None,
            },
            {
                "question_id": "u01",
                "category": "unanswerable",
                "answerability": "unanswerable",
                "answer": None,
                "abstention_reason": "Not in this source.",
                "evidence": [],
                "absence_scope_source_ids": ["source"],
                "absence_screened_passages": 1,
                "scoring_note": None,
            },
        ],
    }
    passages = {"source:1": {"text": text, "source_id": "source"}}
    return gold, questions, passages


def test_ground_truth_validator_checks_exact_quote_and_abstention():
    gold, questions, passages = synthetic_gold()
    assert validate_ground_truth(ROOT, gold, questions, passages, {"source"}) == {
        "answerable": 1,
        "unanswerable": 1,
    }

    corrupt = copy.deepcopy(gold)
    corrupt["labels"][0]["evidence"][0]["quote_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Evidence quote changed"):
        validate_ground_truth(ROOT, corrupt, questions, passages, {"source"})

    unsourced = copy.deepcopy(gold)
    unsourced["labels"][1]["answer"] = "External fact"
    with pytest.raises(ValueError, match="Invalid abstention label"):
        validate_ground_truth(ROOT, unsourced, questions, passages, {"source"})

    stale_scope = copy.deepcopy(gold)
    stale_scope["labels"][1]["absence_screened_passages"] = 2
    with pytest.raises(ValueError, match="Absence scope count changed"):
        validate_ground_truth(ROOT, stale_scope, questions, passages, {"source"})


def test_ground_truth_validator_rejects_wrong_question_set():
    gold, questions, passages = synthetic_gold()
    gold["question_set_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="another question set"):
        validate_ground_truth(ROOT, gold, questions, passages, {"source"})


def test_current_ground_truth_covers_all_questions_when_corpus_available():
    if not (ROOT / "data/processed/pdf_cleaning_report.json").exists():
        pytest.skip("Canonical local corpus is not available")
    assert audit_ground_truth(ROOT) == {"answerable": 45, "unanswerable": 15}
    gold = json.loads((ROOT / GROUND_TRUTH_PATH).read_text(encoding="utf-8"))
    assert gold["labels"][-1]["answer"] is None
