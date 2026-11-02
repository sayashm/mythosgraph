"""Atomic reconciliation of a complete accepted-claim graph snapshot."""

import hashlib
import json

from mythosgraph.graph.constraints import SHOW_CONSTRAINTS, verify_constraints
from mythosgraph.graph.schema import project_ledger

IDENTITIES = {
    "Entity": "entity_id",
    "Claim": "claim_id",
    "Passage": "passage_id",
    "Source": "source_id",
}
RELATIONS = {
    "SUBJECT_OF": ("Entity", "Claim"),
    "OBJECT": ("Claim", "Entity"),
    "SUPPORTED_BY": ("Claim", "Passage"),
    "FROM_SOURCE": ("Passage", "Source"),
    "ALTERNATIVE_ACCOUNT": ("Claim", "Claim"),
    "CONTRADICTS": ("Claim", "Claim"),
}
OWNER = "_mythosgraph_managed"
REVISION = "_mythosgraph_snapshot"


def reconcile_transaction(tx, graph):
    """Apply one full snapshot in a caller-owned transaction; errors roll back."""
    snapshot = hashlib.sha256(
        json.dumps(graph, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    before = {}
    for label, key in IDENTITIES.items():
        before[label] = tx.run(
            f"MATCH (n:{label}) WHERE n.{OWNER} = true RETURN count(n) AS count"
        ).single()["count"]
        for row in graph["nodes"][label]:
            existing = list(
                tx.run(
                    f"MATCH (n:{label} {{{key}: $id}}) RETURN properties(n) AS props",
                    id=row["id"],
                )
            )
            if existing:
                props = existing[0]["props"]
                if props.get(OWNER) is not True and not (
                    label == "Source" and props.get("catalog_loaded") is True
                ):
                    raise ValueError(f"Unmanaged identity collision: {label}")
                immutable = {
                    k: v
                    for k, v in props.items()
                    if k not in (OWNER, REVISION)
                    and not k.startswith(("review_", "catalog_"))
                }
                expected = {
                    k: v
                    for k, v in row["properties"].items()
                    if not k.startswith("review_")
                }
                if immutable != expected:
                    raise ValueError(f"Existing evidence revision differs: {label}")
        assignment = (
            "n += row.properties" if label == "Source" else "n = row.properties"
        )
        tx.run(
            f"UNWIND $rows AS row MERGE (n:{label} {{{key}: row.id}}) SET {assignment}, n.{OWNER} = true, n.{REVISION} = $snapshot",
            rows=graph["nodes"][label],
            snapshot=snapshot,
        ).consume()
    # Refuse to delete nodes attached to relationships owned by another application.
    unsafe = tx.run(
        f"MATCH (n)-[r]-() WHERE n.{OWNER} = true AND coalesce(r.{OWNER}, false) = false RETURN count(r) AS count",
    ).single()["count"]
    if unsafe:
        raise ValueError("Managed node has unmanaged relationships")
    tx.run(f"MATCH ()-[r]->() WHERE r.{OWNER} = true DELETE r").consume()
    tx.run(
        f"MATCH (n:Source) WHERE n.catalog_loaded = true AND n.{OWNER} = true AND n.{REVISION} <> $snapshot REMOVE n.{OWNER}, n.{REVISION}",
        snapshot=snapshot,
    ).consume()
    for label in IDENTITIES:
        tx.run(
            f"MATCH (n:{label}) WHERE n.{OWNER} = true AND n.{REVISION} <> $snapshot DETACH DELETE n",
            snapshot=snapshot,
        ).consume()
    for kind, (start_label, end_label) in RELATIONS.items():
        rows = [r for r in graph["relationships"] if r["type"] == kind]
        tx.run(
            f"UNWIND $rows AS row MATCH (a:{start_label} {{{IDENTITIES[start_label]}: row.start_id}}), (b:{end_label} {{{IDENTITIES[end_label]}: row.end_id}}) MERGE (a)-[r:{kind}]->(b) SET r = row.properties, r.{OWNER} = true, r.{REVISION} = $snapshot",
            rows=rows,
            snapshot=snapshot,
        ).consume()
    counts = {}
    for label, key in IDENTITIES.items():
        actual = [
            r["props"]
            for r in tx.run(
                f"MATCH (n:{label}) WHERE n.{OWNER} = true RETURN properties(n) AS props"
            )
        ]
        expected = {row["id"]: row["properties"] for row in graph["nodes"][label]}
        cleaned = [
            {
                k: v
                for k, v in p.items()
                if k not in (OWNER, REVISION) and not k.startswith("catalog_")
            }
            for p in actual
        ]
        if len(cleaned) != len(expected) or {p[key]: p for p in cleaned} != expected:
            raise ValueError(f"Node reconciliation failed: {label}")
        counts[label] = len(actual)
    actual_edges = []
    for kind, (start_label, end_label) in RELATIONS.items():
        for record in tx.run(
            f"MATCH (a:{start_label})-[r:{kind}]->(b:{end_label}) WHERE r.{OWNER} = true RETURN a.{IDENTITIES[start_label]} AS start, b.{IDENTITIES[end_label]} AS end, properties(r) AS props"
        ):
            actual_edges.append(
                {
                    "type": kind,
                    "start_label": start_label,
                    "start_id": record["start"],
                    "end_label": end_label,
                    "end_id": record["end"],
                    "properties": {
                        k: v
                        for k, v in record["props"].items()
                        if k not in (OWNER, REVISION)
                    },
                }
            )

    def canonical(rows):
        return sorted(json.dumps(row, sort_keys=True) for row in rows)

    if canonical(actual_edges) != canonical(graph["relationships"]):
        raise ValueError("Relationship reconciliation failed")
    return {
        "snapshot_sha256": snapshot,
        "before": before,
        "after": counts,
        "relationships": len(actual_edges),
    }


def import_ledger(driver, ledger, registry, database="neo4j"):
    graph = project_ledger(ledger, registry)
    with driver.session(database=database) as session:
        verify_constraints(record.data() for record in session.run(SHOW_CONSTRAINTS))
        return session.execute_write(reconcile_transaction, graph)
