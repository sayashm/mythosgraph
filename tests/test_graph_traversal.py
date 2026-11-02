import pytest

from mythosgraph.graph.traversal import (
    ancestors_transaction,
    common_ancestors_transaction,
)


def stub(monkeypatch, edges):
    def parents(tx, name, entity_id, limit):
        return {
            "results": [
                {
                    "subject": {"entity_id": parent},
                    "claim": {"claim_id": claim},
                    "passage": {"passage_id": "test:1"},
                    "source": {"source_id": "test"},
                }
                for parent, claim in edges.get(entity_id, [])
            ],
            "truncated": False,
        }

    monkeypatch.setattr("mythosgraph.graph.traversal.query_transaction", parents)


def test_depth_cycle_evidence_and_common_ancestor(monkeypatch):
    stub(
        monkeypatch,
        {
            "entity:child": [("entity:parent", "claim:1")],
            "entity:parent": [("entity:grandparent", "claim:2")],
            "entity:grandparent": [("entity:child", "claim:cycle")],
            "entity:other": [("entity:grandparent", "claim:3")],
        },
    )
    shallow = ancestors_transaction(None, "entity:child", 1)
    assert len(shallow["paths"]) == 1
    result = ancestors_transaction(None, "entity:child", 6)
    assert [p["depth"] for p in result["paths"]] == [1, 2]
    assert len(result["paths"][1]["steps"]) == 2
    common = common_ancestors_transaction(None, "entity:child", "entity:other", 2)
    assert common["results"][0]["ancestor_id"] == "entity:grandparent"
    assert common["derived"]


def test_alternative_assertions_and_truncation(monkeypatch):
    stub(
        monkeypatch,
        {"entity:child": [("entity:parent", "claim:a"), ("entity:parent", "claim:b")]},
    )
    result = ancestors_transaction(None, "entity:child", 2, 1)
    assert len(result["paths"]) == 1 and result["truncated"]
    full = ancestors_transaction(None, "entity:child", 2)
    assert len(full["paths"]) == 2
    assert not full["truncated"]


@pytest.mark.parametrize("depth", [0, 7, True, "3"])
def test_invalid_depth(depth):
    with pytest.raises(ValueError):
        ancestors_transaction(None, "entity:child", depth)


def test_expansion_budget_signals_incomplete(monkeypatch):
    stub(
        monkeypatch,
        {
            "entity:child": [("entity:parent", "claim:a")],
            "entity:parent": [("entity:grandparent", "claim:b")],
        },
    )
    monkeypatch.setattr("mythosgraph.graph.traversal.MAX_EXPANSIONS", 1)
    result = ancestors_transaction(None, "entity:child", 3)
    assert result["truncated"]
    assert len(result["paths"]) == 1


def test_live_multigeneration():
    import os

    if os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1":
        pytest.skip("Opt-in live Neo4j")
    from dotenv import load_dotenv
    from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

    from mythosgraph.extraction.provenance import ClaimLedger, review_candidate
    from mythosgraph.graph.connection import connect
    from mythosgraph.graph.importer import reconcile_transaction
    from mythosgraph.graph.schema import project_ledger

    load_dotenv(".env")
    ledger = ClaimLedger()
    for index, (parent, child) in enumerate(
        [("Zeus", "Hera"), ("Hera", "Heracles"), ("Hera", "Hebe")]
    ):
        payload, passage = candidate(
            locator=f"synthetic-traversal-{index}",
            text=f"{parent} is a parent of {child}.",
            subject=parent,
            object_name=child,
        )
        ledger.add_review(
            review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
        )
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                paths = ancestors_transaction(tx, "entity:heracles", 2)
                assert [p["ancestor_id"] for p in paths["paths"]] == [
                    "entity:hera",
                    "entity:zeus",
                ]
                assert len(paths["paths"][1]["steps"]) == 2
                common = common_ancestors_transaction(
                    tx, "entity:heracles", "entity:hebe", 2
                )
                assert {r["ancestor_id"] for r in common["results"]} == {
                    "entity:hera",
                    "entity:zeus",
                }
            finally:
                tx.rollback()
