from dataclasses import replace

import pytest
from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

from mythosgraph.extraction.provenance import (
    ClaimLedger,
    ReviewDecision,
    review_candidate,
)
from mythosgraph.graph.schema import project_ledger


def test_projection_preserves_evidence_path_and_scalar_properties():
    payload, passage = candidate(
        locator="synthetic", text="Zeus fathered Heracles.", subject="Zeus"
    )
    reviewed = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger = ClaimLedger()
    ledger.add_review(reviewed)
    graph = project_ledger(ledger, REGISTRY)
    assert {label: len(rows) for label, rows in graph["nodes"].items()} == {
        "Entity": 2,
        "Claim": 1,
        "Passage": 1,
        "Source": 1,
    }
    assert {edge["type"] for edge in graph["relationships"]} == {
        "SUBJECT_OF",
        "OBJECT",
        "SUPPORTED_BY",
        "FROM_SOURCE",
    }
    for rows in graph["nodes"].values():
        for row in rows:
            assert all(
                isinstance(value, (str, bool, int, float))
                for value in row["properties"].values()
            )
    ledger.add_review(
        replace(
            reviewed,
            decision=ReviewDecision(
                "rejected", "reviewer-2", "2026-11-03T12:00:00+00:00", "Unsupported"
            ),
        )
    )
    assert project_ledger(ledger, REGISTRY)["nodes"]["Claim"] == []


def test_different_passages_keep_separate_assertions():
    ledger = ClaimLedger()
    for locator in ("synthetic-a", "synthetic-b"):
        payload, passage = candidate(
            locator=locator, text="Zeus fathered Heracles.", subject="Zeus"
        )
        ledger.add_review(
            review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
        )
    graph = project_ledger(ledger, REGISTRY)
    assert len(graph["nodes"]["Claim"]) == 2
    assert len(graph["nodes"]["Source"]) == 1
    assert len(graph["nodes"]["Passage"]) == 2


def test_tampered_claim_cannot_be_projected():
    payload, passage = candidate(
        locator="synthetic", text="Zeus fathered Heracles.", subject="Zeus"
    )
    reviewed = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger = ClaimLedger()
    ledger.add_review(reviewed)
    ledger.assertions[reviewed.assertion.claim_id] = replace(
        reviewed.assertion, predicate="CHILD_OF"
    )
    with pytest.raises(ValueError, match="Claim ID"):
        project_ledger(ledger, REGISTRY)
