import os

import pytest
from dotenv import load_dotenv
from test_claim_provenance import REGISTRY, SCHEMA, SOURCE, approved, candidate

from mythosgraph.extraction.provenance import ClaimLedger, review_candidate
from mythosgraph.graph.audit import audit_snapshot, audit_transaction
from mythosgraph.graph.connection import connect
from mythosgraph.graph.importer import reconcile_transaction
from mythosgraph.graph.schema import project_ledger


def test_catalog_only_is_valid():
    source = {
        "internal_id": "s",
        "labels": ["Source"],
        "properties": {
            "source_id": "source",
            "schema_version": "1.0",
            "catalog_loaded": True,
        },
    }
    assert audit_snapshot([source], [])["valid"]


def test_orphan_duplicate_and_invalid_claim_are_reported():
    nodes = [
        {
            "internal_id": str(i),
            "labels": ["Claim"],
            "properties": {
                "claim_id": "same",
                "schema_version": "1.0",
                "_mythosgraph_managed": True,
                "predicate": "CHILD_OF",
            },
        }
        for i in range(2)
    ]
    report = audit_snapshot(nodes, [])
    codes = {i["code"] for i in report["issues"]}
    assert {
        "duplicate_identity",
        "claim_evidence_cardinality",
        "claim_endpoint_cardinality",
        "invalid_claim_relation",
        "unapproved_claim",
    } <= codes
    assert not report["valid"]


@pytest.mark.skipif(os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1", reason="Opt-in Neo4j")
def test_live_valid_graph_and_broken_evidence():
    load_dotenv(".env")
    payload, passage = candidate(
        locator="synthetic-audit", text="Zeus fathered Heracles.", subject="Zeus"
    )
    ledger = ClaimLedger()
    reviewed = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger.add_review(reviewed)
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                report = audit_transaction(tx, {passage["passage_id"]: passage})
                assert report["valid"], report["issues"]
                tx.run(
                    'MATCH (c:Claim {claim_id: $id}) SET c.evidence_start = 99999, c.predicate = "CHILD_OF"',
                    id=reviewed.assertion.claim_id,
                ).consume()
                report = audit_transaction(tx, {passage["passage_id"]: passage})
                codes = {i["code"] for i in report["issues"]}
                assert {"invalid_evidence_span", "invalid_claim_relation"} <= codes
                tx.run(
                    "MATCH (c:Claim {claim_id: $id})-[r:SUPPORTED_BY]->() DELETE r",
                    id=reviewed.assertion.claim_id,
                ).consume()
                assert "claim_evidence_cardinality" in {
                    i["code"] for i in audit_transaction(tx)["issues"]
                }
            finally:
                tx.rollback()


def test_cycles_and_duplicate_edges_are_reported():
    nodes = []
    for label, identity, props in [
        ("Entity", "a", {"entity_id": "entity:a", "entity_type": "Deity"}),
        ("Entity", "b", {"entity_id": "entity:b", "entity_type": "Deity"}),
        ("Claim", "c1", {"claim_id": "claim:1", "predicate": "PARENT_OF"}),
        ("Claim", "c2", {"claim_id": "claim:2", "predicate": "PARENT_OF"}),
    ]:
        nodes.append(
            {
                "internal_id": identity,
                "labels": [label],
                "properties": {
                    "schema_version": "1.0",
                    "_mythosgraph_managed": True,
                    **props,
                },
            }
        )
    edges = []
    for start, kind, end in [
        ("a", "SUBJECT_OF", "c1"),
        ("c1", "OBJECT", "b"),
        ("b", "SUBJECT_OF", "c2"),
        ("c2", "OBJECT", "a"),
    ]:
        edges.append(
            {
                "internal_id": str(len(edges)),
                "start": start,
                "end": end,
                "type": kind,
                "properties": {"_mythosgraph_managed": True},
            }
        )
    assert "parent_cycle" in {i["code"] for i in audit_snapshot(nodes, edges)["issues"]}
    edges.append({**edges[0], "internal_id": "duplicate"})
    assert "duplicate_relationship" in {
        i["code"] for i in audit_snapshot(nodes, edges)["issues"]
    }
