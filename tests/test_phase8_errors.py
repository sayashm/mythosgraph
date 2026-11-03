"""Verify observational error buckets and frozen-run completeness."""

from pathlib import Path

import pytest

from mythosgraph.evaluation.phase8_errors import analyze_run, triage_bucket

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "data/answers/phase8/20261102_task83"


@pytest.mark.parametrize(
    ("method", "answerability", "verdict", "status", "rank", "selected", "expected"),
    [
        ("vector", "answerable", "correct", "answered", None, False, "correct"),
        (
            "graph",
            "answerable",
            "incorrect",
            "insufficient_evidence",
            None,
            False,
            "graph_not_ready",
        ),
        (
            "hybrid",
            "answerable",
            "incorrect",
            "invalid_output",
            1,
            True,
            "model_output_invalid",
        ),
        (
            "vector",
            "unanswerable",
            "incorrect",
            "answered",
            None,
            None,
            "abstention_failure",
        ),
        (
            "vector",
            "answerable",
            "incorrect",
            "answered",
            None,
            False,
            "exact_gold_not_retrieved",
        ),
        (
            "vector",
            "answerable",
            "partial",
            "answered",
            8,
            False,
            "exact_gold_not_selected",
        ),
        (
            "vector",
            "answerable",
            "incorrect",
            "answered",
            3,
            True,
            "answer_synthesis_failure",
        ),
    ],
)
def test_triage_is_observational_and_exclusive(
    method, answerability, verdict, status, rank, selected, expected
):
    assert (
        triage_bucket(
            method,
            answerability,
            verdict,
            status,
            exact_gold_rank=rank,
            exact_gold_selected=selected,
        )
        == expected
    )


@pytest.mark.skipif(not RUN.is_dir(), reason="Local Phase 8 run is ignored by Git")
def test_frozen_run_has_one_triage_row_per_method_question():
    result = analyze_run(ROOT, RUN)
    assert len(result["per_response"]) == 180
    assert result["graph_plan_statuses"] == {"no_entity": 40, "unsupported": 20}
    assert result["model_invalid_json_count"] == 0
    assert result["source_ingestion_audit"]["source_count"] == 6
    assert len(result["relation_subset_graph_plans"]) == 6
    assert result["summary"]["vector"]["omitted_context_items"] == 956
    assert all(
        sum(group["triage_buckets"].values()) == 60
        for group in result["summary"].values()
    )
