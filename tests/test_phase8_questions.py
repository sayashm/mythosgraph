import copy
import json
import unicodedata
from pathlib import Path

import pytest

from mythosgraph.evaluation.phase8_questions import (
    _normalized_question,
    load_question_set,
    validate_question_set,
)

ROOT = Path(__file__).resolve().parents[1]
SOURCE_MANIFEST = (ROOT / "data/sources.json").read_bytes()


def test_frozen_set_has_balanced_categories_and_no_prior_exact_questions():
    question_set, counts = load_question_set(ROOT)
    assert len(question_set["questions"]) == 60
    assert counts == {
        "alternative_accounts": 15,
        "multi_hop": 15,
        "simple": 15,
        "unanswerable": 15,
    }

    pilot = json.loads((ROOT / "data/eval/pilot_questions.json").read_text())
    retrieval = json.loads((ROOT / "data/eval/retrieval_queries.json").read_text())
    previous = {
        _normalized_question(item["question"]) for item in pilot["questions"]
    } | {_normalized_question(item["query"]) for item in retrieval["queries"]}
    assert not previous.intersection(
        _normalized_question(item["question"]) for item in question_set["questions"]
    )


def test_question_set_rejects_changed_source_manifest_and_label_leakage():
    question_set, _ = load_question_set(ROOT)
    with pytest.raises(ValueError, match="different source manifest"):
        validate_question_set(question_set, b"different sources")

    with_gold = copy.deepcopy(question_set)
    with_gold["questions"][0]["answer"] = "a label"
    with pytest.raises(ValueError, match="exclude answers"):
        validate_question_set(with_gold, SOURCE_MANIFEST)


def test_question_set_rejects_duplicate_ids_and_normalized_text():
    question_set, _ = load_question_set(ROOT)
    duplicate_id = copy.deepcopy(question_set)
    duplicate_id["questions"][1]["question_id"] = "s01"
    with pytest.raises(ValueError, match="Duplicate question ID"):
        validate_question_set(duplicate_id, SOURCE_MANIFEST)

    duplicate_text = copy.deepcopy(question_set)
    duplicate_text["questions"][1]["question"] = unicodedata.normalize(
        "NFKC", duplicate_text["questions"][0]["question"]
    ).upper()
    with pytest.raises(ValueError, match="Duplicate question text"):
        validate_question_set(duplicate_text, SOURCE_MANIFEST)


def test_question_set_requires_all_four_probe_types():
    question_set, _ = load_question_set(ROOT)
    imbalanced = copy.deepcopy(question_set)
    imbalanced["questions"] = [
        item
        for item in imbalanced["questions"]
        if item["question_id"] not in {f"u{number:02d}" for number in range(10, 16)}
    ]
    with pytest.raises(ValueError, match="not sufficiently represented"):
        validate_question_set(imbalanced, SOURCE_MANIFEST)
