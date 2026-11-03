"""Bound Phase 8 metrics to the frozen run and reviewed labels."""

import subprocess
import sys
from pathlib import Path

import pytest

from mythosgraph.evaluation.phase8_metrics import (
    _percentile,
    _relation_key,
    run_sha256,
    score_run,
)

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "data/answers/phase8/20261102_task83"


def test_percentile_interpolates_without_extrapolating():
    assert _percentile([1.0, 3.0, 5.0], 0.95) == pytest.approx(4.8)


def test_spouse_match_is_symmetric_but_source_bound():
    assert _relation_key("SPOUSE_OF", "Hebe", "Heracles", "source:a") == _relation_key(
        "SPOUSE_OF", "Heracles", "Hebe", "source:a"
    )
    assert _relation_key("SPOUSE_OF", "Hebe", "Heracles", "source:a") != _relation_key(
        "SPOUSE_OF", "Heracles", "Hebe", "source:b"
    )
    assert _relation_key("PARENT_OF", "A", "B", "source:a") != _relation_key(
        "PARENT_OF", "B", "A", "source:a"
    )


@pytest.mark.skipif(not RUN.is_dir(), reason="Local baseline run is ignored by Git")
def test_frozen_run_scores_all_methods_and_reviewed_relation_subset():
    result = score_run(ROOT, RUN)
    assert len(result["per_question"]) == 180
    assert sum(result["summary"]["graph"]["answer_verdict_counts"].values()) == 60
    assert result["summary"]["graph"]["relationship_count"] == 0
    assert (
        result["summary"]["vector"]["retrieval_macro_recall_at_k"]["20"]
        == result["summary"]["hybrid"]["retrieval_macro_recall_at_k"]["20"]
    )
    subset = result["relation_subset"]
    assert subset["status"] == "reviewed_scoped_subset"
    assert subset["gold_relations"] == 7
    assert all(
        item["precision"] is None and item["recall"] == 0
        for item in subset["methods"].values()
    )


@pytest.mark.skipif(not RUN.is_dir(), reason="Local baseline run is ignored by Git")
def test_saved_run_digest_is_stable():
    assert (
        run_sha256(RUN)
        == "486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3"
    )


@pytest.mark.skipif(not RUN.is_dir(), reason="Local canonical corpus is ignored by Git")
def test_reviewed_relation_gold_is_source_bound():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/validate_phase8_relation_gold.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "7 relations on 6 questions" in result.stdout
