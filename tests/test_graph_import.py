"""Opt-in live regression; all synthetic writes are rolled back."""

import os
from dataclasses import replace
from pathlib import Path

import pytest
from dotenv import load_dotenv
from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

from mythosgraph.extraction.provenance import (
    ClaimLedger,
    ReviewDecision,
    review_candidate,
)
from mythosgraph.graph.connection import connect
from mythosgraph.graph.importer import reconcile_transaction
from mythosgraph.graph.schema import project_ledger


@pytest.mark.skipif(
    os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1", reason="Opt-in live Neo4j test"
)
def test_live_repeat_reject_and_collision_rollback():
    load_dotenv(Path(".env"))
    ledger = ClaimLedger()
    payload, passage = candidate(
        locator="synthetic-import", text="Zeus fathered Heracles.", subject="Zeus"
    )
    reviewed = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger.add_review(reviewed)
    graph = project_ledger(ledger, REGISTRY)
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                first = reconcile_transaction(tx, graph)
                second = reconcile_transaction(tx, graph)
                assert (
                    first["after"]
                    == second["after"]
                    == {"Entity": 2, "Claim": 1, "Passage": 1, "Source": 1}
                )
                assert first["relationships"] == second["relationships"] == 4
                ledger.add_review(
                    replace(
                        reviewed,
                        decision=ReviewDecision(
                            "rejected",
                            "reviewer-2",
                            "2026-11-04T12:00:00+00:00",
                            "Unsupported",
                        ),
                    )
                )
                empty = reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                assert sum(empty["after"].values()) == 0
                tx.run(
                    "CREATE (:Entity {entity_id: $id})",
                    id=reviewed.assertion.subject_id,
                ).consume()
                with pytest.raises(ValueError, match="Unmanaged"):
                    reconcile_transaction(tx, graph)
            finally:
                tx.rollback()
