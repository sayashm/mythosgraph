"""Read-only structural and canonical-evidence audit for the MVP graph."""

from collections import Counter, defaultdict

from neo4j import unit_of_work

from mythosgraph.extraction.entity_resolution import FIGURE_TYPES
from mythosgraph.graph.constraints import SHOW_CONSTRAINTS, verify_constraints
from mythosgraph.graph.importer import IDENTITIES, RELATIONS
from mythosgraph.graph.schema import PREDICATES


def audit_snapshot(nodes, edges, passages=None, sources=None):
    issues = []

    def issue(code, identity):
        issues.append({"code": code, "identity": identity})

    by_internal = {n["internal_id"]: n for n in nodes}
    counts = Counter()
    identities = Counter()
    incoming, outgoing = defaultdict(list), defaultdict(list)
    for edge in edges:
        incoming[edge["end"]].append(edge)
        outgoing[edge["start"]].append(edge)
        start, end = by_internal.get(edge["start"]), by_internal.get(edge["end"])
        expected = RELATIONS.get(edge["type"])
        if (
            not expected
            or not start
            or not end
            or expected[0] not in start["labels"]
            or expected[1] not in end["labels"]
        ):
            issue("invalid_relationship", edge["internal_id"])
        if edge["properties"].get("_mythosgraph_managed") is not True:
            issue("unmanaged_relationship", edge["internal_id"])
    edge_keys = Counter((e["start"], e["type"], e["end"]) for e in edges)
    for key, count in edge_keys.items():
        if count > 1:
            issue("duplicate_relationship", str(key))
    parent_pairs = defaultdict(list)
    assertion_keys = Counter()
    for node in nodes:
        labels, props, internal = (
            node["labels"],
            node["properties"],
            node["internal_id"],
        )
        known = [label for label in labels if label in IDENTITIES]
        if len(known) != 1:
            issue("invalid_node_labels", internal)
            continue
        label = known[0]
        counts[label] += 1
        identity = props.get(IDENTITIES[label])
        if not isinstance(identity, str) or not identity.strip():
            issue("missing_identity", internal)
        else:
            identities[(label, identity)] += 1
        if props.get("schema_version") != "1.0":
            issue("invalid_schema_version", identity)
        if props.get("_mythosgraph_managed") is not True and not (
            label == "Source" and props.get("catalog_loaded") is True
        ):
            issue("unmanaged_node", identity)
        if label == "Entity":
            if props.get("entity_type") not in FIGURE_TYPES:
                issue("invalid_entity_type", identity)
            if not any(
                e["type"] == "SUBJECT_OF" for e in outgoing[internal]
            ) and not any(e["type"] == "OBJECT" for e in incoming[internal]):
                issue("orphan_entity", identity)
        elif label == "Source":
            if not incoming[internal] and props.get("catalog_loaded") is not True:
                issue("orphan_source", identity)
            if sources is not None:
                source = sources.get(identity)
                if (
                    source is None
                    or props.get("source_sha256") != source.sha256
                    or props.get("source_url") != source.source_url
                ):
                    issue("source_corpus_mismatch", identity)
        elif label == "Passage":
            refs = [e for e in outgoing[internal] if e["type"] == "FROM_SOURCE"]
            if len(refs) != 1:
                issue("passage_source_cardinality", identity)
            elif (target := by_internal.get(refs[0]["end"])) and target[
                "properties"
            ].get("source_id") != props.get("source_id"):
                issue("passage_source_mismatch", identity)
            if not any(e["type"] == "SUPPORTED_BY" for e in incoming[internal]):
                issue("orphan_passage", identity)
            if passages is not None:
                import hashlib

                passage = passages.get(identity)
                if (
                    passage is None
                    or props.get("text_sha256")
                    != hashlib.sha256(passage["text"].encode()).hexdigest()
                ):
                    issue("passage_corpus_mismatch", identity)
        elif label == "Claim":
            subjects = [e for e in incoming[internal] if e["type"] == "SUBJECT_OF"]
            objects = [e for e in outgoing[internal] if e["type"] == "OBJECT"]
            evidence = [e for e in outgoing[internal] if e["type"] == "SUPPORTED_BY"]
            if len(subjects) != 1 or len(objects) != 1:
                issue("claim_endpoint_cardinality", identity)
            if len(evidence) != 1:
                issue("claim_evidence_cardinality", identity)
            if (
                props.get("predicate") not in PREDICATES
                or props.get("basis") != "explicit"
            ):
                issue("invalid_claim_relation", identity)
            if props.get("review_outcome") != "accepted" or not all(
                props.get("review_check_" + k) is True
                for k in (
                    "relation_supported",
                    "direction_correct",
                    "explicit_basis",
                    "identities_confirmed",
                    "attribution_correct",
                )
            ):
                issue("unapproved_claim", identity)
            if len(subjects) == len(objects) == 1:
                a, b = subjects[0]["start"], objects[0]["end"]
                subject = by_internal.get(a, {}).get("properties", {}).get("entity_id")
                object_id = (
                    by_internal.get(b, {}).get("properties", {}).get("entity_id")
                )
                if (
                    props.get("predicate") in ("SIBLING_OF", "SPOUSE_OF")
                    and isinstance(subject, str)
                    and isinstance(object_id, str)
                    and subject > object_id
                ):
                    issue("noncanonical_symmetric_pair", identity)
                if len(evidence) == 1:
                    pair = (
                        tuple(sorted((a, b)))
                        if props.get("predicate") in ("SIBLING_OF", "SPOUSE_OF")
                        else (a, b)
                    )
                    assertion_keys[
                        (
                            pair,
                            props.get("predicate"),
                            evidence[0]["end"],
                            props.get("attribution_start"),
                            props.get("attribution_end"),
                        )
                    ] += 1
                if a == b:
                    issue("self_relation", identity)
                if props.get("predicate") == "PARENT_OF":
                    parent_pairs[a].append(b)
            if len(evidence) == 1 and (target := by_internal.get(evidence[0]["end"])):
                p = target["properties"]
                if props.get("passage_text_sha256") != p.get("text_sha256"):
                    issue("claim_passage_hash_mismatch", identity)
                source_edges = [
                    e
                    for e in outgoing[target["internal_id"]]
                    if e["type"] == "FROM_SOURCE"
                ]
                if len(source_edges) == 1 and (
                    source := by_internal.get(source_edges[0]["end"])
                ):
                    if props.get("source_sha256") != source["properties"].get(
                        "source_sha256"
                    ):
                        issue("claim_source_hash_mismatch", identity)
                if passages is not None:
                    passage = passages.get(p.get("passage_id"))
                    for field in ("subject", "object", "evidence", "attribution"):
                        if field == "attribution" and field + "_text" not in props:
                            continue
                        start, end, text = (
                            props.get(field + "_" + suffix)
                            for suffix in ("start", "end", "text")
                        )
                        if (
                            passage is None
                            or type(start) is not int
                            or type(end) is not int
                            or not 0 <= start < end <= len(passage["text"])
                            or passage["text"][start:end] != text
                        ):
                            issue("invalid_" + field + "_span", identity)
    for key, count in assertion_keys.items():
        if count > 1:
            issue("duplicate_assertion", str(key))
    for (label, identity), count in identities.items():
        if count > 1:
            issue("duplicate_identity", label + ":" + identity)
    # Iterative cycle detection avoids recursive stack limits.
    state = {}
    for root in parent_pairs:
        stack = [(root, False)]
        while stack:
            current, leaving = stack.pop()
            if leaving:
                state[current] = 2
            elif state.get(current) == 1:
                issue("parent_cycle", current)
            elif state.get(current) != 2:
                state[current] = 1
                stack.append((current, True))
                stack.extend((child, False) for child in parent_pairs.get(current, []))
    return {
        "audit_version": "1.0",
        "counts": {label: counts[label] for label in IDENTITIES},
        "relationships": len(edges),
        "issues": issues,
        "valid": not issues,
    }


@unit_of_work(timeout=30)
def audit_transaction(tx, passages=None, sources=None):
    nodes = [
        r.data()
        for r in tx.run(
            "MATCH (n) WHERE n:Entity OR n:Claim OR n:Passage OR n:Source RETURN elementId(n) AS internal_id, labels(n) AS labels, properties(n) AS properties"
        )
    ]
    edges = [
        r.data()
        for r in tx.run(
            "MATCH (a)-[r]->(b) WHERE a:Entity OR a:Claim OR a:Passage OR a:Source OR b:Entity OR b:Claim OR b:Passage OR b:Source RETURN elementId(r) AS internal_id, elementId(a) AS start, elementId(b) AS end, type(r) AS type, properties(r) AS properties"
        )
    ]
    report = audit_snapshot(nodes, edges, passages, sources)
    try:
        verify_constraints(r.data() for r in tx.run(SHOW_CONSTRAINTS))
    except ValueError as error:
        report["issues"].append({"code": "constraint_failure", "identity": str(error)})
        report["valid"] = False
    return report


def audit_graph(driver, database="neo4j", passages=None, sources=None):
    with driver.session(database=database) as session:
        return session.execute_read(audit_transaction, passages, sources)
