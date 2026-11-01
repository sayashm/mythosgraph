import os

import pytest
from dotenv import load_dotenv
from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

from mythosgraph.extraction.provenance import ClaimLedger, review_candidate
from mythosgraph.graph.connection import connect
from mythosgraph.graph.importer import reconcile_transaction
from mythosgraph.graph.queries import prepare_query, query_transaction
from mythosgraph.graph.schema import project_ledger


@pytest.mark.parametrize(
    "name,identifier,limit",
    [
        ("raw cypher", "entity:zeus", 1),
        ("parents", "entity:zeus' DELETE n", 1),
        ("parents", "entity:zeus", True),
        ("parents", "entity:zeus", 101),
    ],
)
def test_invalid_inputs_fail(name, identifier, limit):
    with pytest.raises(ValueError):
        prepare_query(name, identifier, limit)


def test_parameterized_identifier():
    query, parameters = prepare_query("parents", "entity:zeus", 10)
    assert "entity:zeus" not in query
    assert parameters == {"entity_id": "entity:zeus", "fetch_limit": 11}


@pytest.mark.skipif(
    os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1", reason="Opt-in live Neo4j"
)
def test_live_direction_symmetry_evidence_and_limits():
    load_dotenv(".env")
    ledger = ClaimLedger()
    for locator, text, subject, object_name, predicate in [
        (
            "synthetic-parent-a",
            "Zeus fathered Heracles.",
            "Zeus",
            "Heracles",
            "PARENT_OF",
        ),
        (
            "synthetic-parent-b",
            "Zeus fathered Heracles.",
            "Zeus",
            "Heracles",
            "PARENT_OF",
        ),
        ("synthetic-spouse", "Hera married Zeus.", "Hera", "Zeus", "SPOUSE_OF"),
        (
            "synthetic-sibling",
            "Hera is a sibling of Zeus.",
            "Hera",
            "Zeus",
            "SIBLING_OF",
        ),
    ]:
        payload, passage = candidate(
            locator=locator,
            text=text,
            subject=subject,
            object_name=object_name,
            predicate=predicate,
        )
        ledger.add_review(
            review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
        )
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                parents = query_transaction(tx, "parents", "entity:heracles")
                assert len(parents["results"]) == 2
                assert not query_transaction(tx, "parents", "entity:zeus")["results"]
                assert (
                    len(query_transaction(tx, "children", "entity:zeus")["results"])
                    == 2
                )
                assert query_transaction(tx, "parents", "entity:heracles", 1)[
                    "truncated"
                ]
                for name in ("spouses", "siblings"):
                    assert (
                        len(query_transaction(tx, name, "entity:hera")["results"]) == 1
                    )
                    assert (
                        len(query_transaction(tx, name, "entity:zeus")["results"]) == 1
                    )
                row = parents["results"][0]
                assert row["claim"]["evidence_text"] == "Zeus fathered Heracles."
                assert row["passage"]["source_id"] == row["source"]["source_id"]
                assert (
                    len(
                        query_transaction(tx, "claim", row["claim"]["claim_id"])[
                            "results"
                        ]
                    )
                    == 1
                )
                assert not query_transaction(tx, "claims", "entity:unknown")["results"]
            finally:
                tx.rollback()
