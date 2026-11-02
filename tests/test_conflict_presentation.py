import copy
import os

import pytest
from dotenv import load_dotenv
from test_context_fusion import QUESTION, claim, graph
from test_hybrid_answer_generation import FakeLLM, payload

from mythosgraph.hybrid.answer_generation import generate_answer
from mythosgraph.hybrid.context_fusion import fuse_context


def linked_graph(kind="CONTRADICTS"):
    left, right = claim(), claim("claim:b", "entity:poseidon")
    right["claim"]["evidence_text"] = "Poseidon fathered Zeus."
    right["claim"]["attribution_text"] = "Some say"
    return graph(
        [left],
        conflicts=[
            {
                "link_id": "link:1",
                "kind": kind,
                "left": left,
                "right": right,
                "review": {
                    "reviewer_id": "human-1",
                    "reviewed_at": "2026-11-02T12:00:00+00:00",
                    "rationale": "Different father accounts",
                },
            }
        ],
    )


@pytest.mark.parametrize("kind", ["CONTRADICTS", "ALTERNATIVE_ACCOUNT"])
def test_both_accounts_are_presented_without_model_deciding(kind):
    fused = fuse_context(QUESTION, linked_graph(kind))
    assert len(fused["units"]) == 2 and len(fused["conflicts"]) == 1
    result = generate_answer(QUESTION, fused, FakeLLM(payload()))
    assert result["valid"]
    conflict = result["conflicts"][0]
    assert conflict["kind"] == kind
    assert [a["claim_id"] for a in conflict["accounts"]] == ["claim:a", "claim:b"]
    assert conflict["accounts"][1]["evidence"]["attribution_text"] == "Some say"
    assert conflict["resolution"] == "unresolved_accounts_preserved"


def test_model_cannot_merge_reviewed_accounts_in_one_statement():
    fused = fuse_context(QUESTION, linked_graph())
    value = payload()
    value["statements"][0]["evidence_labels"].append("E2")
    value["statements"][0]["support_quotes"].append(
        {"label": "E2", "text": "Poseidon fathered Zeus."}
    )
    result = generate_answer(QUESTION, fused, FakeLLM(value))
    assert not result["valid"] and result["answer"] is None
    assert len(result["conflicts"][0]["accounts"]) == 2


def test_separate_model_statements_are_valid():
    fused = fuse_context(QUESTION, linked_graph())
    value = payload()
    other = copy.deepcopy(value["statements"][0])
    other.update(
        text="Another account names Poseidon.",
        evidence_labels=["E2"],
        support_quotes=[{"label": "E2", "text": "Poseidon fathered Zeus."}],
    )
    value["statements"].append(other)
    assert generate_answer(QUESTION, fused, FakeLLM(value))["valid"]


def test_budget_does_not_render_one_sided_conflict():
    fused = fuse_context(QUESTION, linked_graph(), max_items=1)
    assert fused["conflicts"] == []
    assert fused["incomplete"]
    assert fused["conflict_summary"]["retrieved"] == 1
    assert fused["conflict_summary"]["included"] == 0


def test_multiple_parents_without_review_link_do_not_imply_conflict():
    fused = fuse_context(
        QUESTION, graph([claim(), claim("claim:b", "entity:poseidon")])
    )
    assert fused["conflicts"] == []
    assert fused["conflict_summary"]["retrieval_status"] == "not_checked"


@pytest.mark.skipif(os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1", reason="Opt-in Neo4j")
def test_live_reviewed_link_adds_counterpart_evidence():
    from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

    from mythosgraph.extraction.provenance import (
        AccountLink,
        ClaimLedger,
        review_candidate,
    )
    from mythosgraph.graph.connection import connect
    from mythosgraph.graph.importer import reconcile_transaction
    from mythosgraph.graph.schema import project_ledger
    from mythosgraph.hybrid.graph_retrieval import (
        execute_plan_transaction,
        plan_graph_question,
    )

    load_dotenv(".env")
    ledger = ClaimLedger()
    ids = []
    for parent in ("Zeus", "Poseidon"):
        proposal, passage = candidate(
            locator="synthetic-conflict-" + parent,
            text=f"{parent} fathered Heracles.",
            subject=parent,
        )
        reviewed = review_candidate(
            proposal, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
        )
        ledger.add_review(reviewed)
        ids.append(reviewed.assertion.claim_id)
    ledger.add_link(
        AccountLink(
            *ids,
            "contradicts",
            "human-1",
            "2026-11-02T12:00:00+00:00",
            "Different named fathers",
        )
    )
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                # Only Zeus's claim is a direct child-search hit; counterpart is Poseidon's.
                result = execute_plan_transaction(
                    tx, plan_graph_question("List children of Zeus.", REGISTRY)
                )
                assert len(result["evidence"]) == 1
                assert len(result["conflicts"]) == 1
                assert {
                    result["conflicts"][0][side]["subject"]["entity_id"]
                    for side in ("left", "right")
                } == {"entity:zeus", "entity:poseidon"}
                question = "Do sources disagree about parents of Heracles?"
                result = execute_plan_transaction(
                    tx, plan_graph_question(question, REGISTRY)
                )
                assert len(result["evidence"]) == 2 and len(result["conflicts"]) == 1
                assert (
                    len(
                        fuse_context(question, {"question": question, **result})[
                            "conflicts"
                        ]
                    )
                    == 1
                )
            finally:
                tx.rollback()


def test_known_incompatible_accounts_are_not_composed_into_ancestry():
    supplied = linked_graph()
    left, right = supplied["conflicts"][0]["left"], supplied["conflicts"][0]["right"]
    right["object"]["entity_id"] = "entity:cronus"
    path = {
        "ancestor_id": "entity:poseidon",
        "entity_ids": ["entity:zeus", "entity:cronus", "entity:poseidon"],
        "steps": [left, right],
    }
    supplied["evidence"] = [path]
    fused = fuse_context(QUESTION, supplied)
    assert fused["paths"] == []
    assert len(fused["conflicts"]) == 1
    assert any(
        item["reason"] == "incompatible_account_path" for item in fused["omitted"]
    )


def test_missing_counterpart_or_invalid_link_marks_incomplete(monkeypatch):
    from types import SimpleNamespace

    from mythosgraph.graph.conflicts import conflicts_transaction

    left, right = "claim:" + "a" * 64, "claim:" + "b" * 64
    row = {
        "left_id": left,
        "right_id": right,
        "kind": "CONTRADICTS",
        "reviewer_id": "human",
        "reviewed_at": "2026-11-02T12:00:00+00:00",
        "rationale": "Reviewed",
    }
    tx = SimpleNamespace(run=lambda *a, **k: [row])
    monkeypatch.setattr(
        "mythosgraph.graph.conflicts.query_transaction",
        lambda *a, **k: {"results": [], "truncated": False},
    )
    result = conflicts_transaction(tx, [left])
    assert result == {"conflicts": [], "truncated": True}
    row["right_id"] = None
    assert conflicts_transaction(tx, [left])["truncated"]
    with pytest.raises(ValueError):
        conflicts_transaction(tx, ["not-a-claim"])
