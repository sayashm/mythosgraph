"""Projection of reviewed assertions to evidence graph schema 1.0."""

from dataclasses import asdict

from mythosgraph.extraction.entity_resolution import FIGURE_TYPES, EntityRegistry
from mythosgraph.extraction.provenance import ClaimLedger, ReviewedClaim

GRAPH_SCHEMA_VERSION = "1.0"
PREDICATES = frozenset({"PARENT_OF", "SIBLING_OF", "SPOUSE_OF"})


def project_ledger(ledger: ClaimLedger, registry: EntityRegistry) -> dict:
    """Return scalar Neo4j rows; reject conflicting corpus revisions."""
    checked = ClaimLedger()
    for claim_id, assertion in ledger.assertions.items():
        for decision in ledger.reviews[claim_id]:
            checked.add_review(ReviewedClaim(assertion, decision))
    nodes = {label: {} for label in ("Entity", "Claim", "Passage", "Source")}
    edges = []

    def node(label, identity, properties):
        properties = {k: v for k, v in properties.items() if v is not None}
        row = {
            "id": identity,
            "properties": {"schema_version": GRAPH_SCHEMA_VERSION, **properties},
        }
        previous = nodes[label].get(identity)
        if previous is not None and previous != row:
            raise ValueError(f"Conflicting {label} revision: {identity}")
        nodes[label][identity] = row

    def edge(kind, start_label, start, end_label, end, properties=None):
        edges.append(
            {
                "type": kind,
                "start_label": start_label,
                "start_id": start,
                "end_label": end_label,
                "end_id": end,
                "properties": properties or {},
            }
        )

    for assertion in checked.accepted_claims():
        if assertion.predicate not in PREDICATES or assertion.basis != "explicit":
            raise ValueError("Unsupported claim relation")
        if assertion.subject_id == assertion.object_id:
            raise ValueError("Self relation")
        if (
            assertion.predicate != "PARENT_OF"
            and assertion.subject_id > assertion.object_id
        ):
            raise ValueError("Symmetric pair is not canonical")
        for endpoint in ("subject", "object"):
            entity_id = getattr(assertion, endpoint + "_id")
            identity = registry.identities.get(entity_id)
            if (
                identity is None
                or identity.entity_type not in FIGURE_TYPES
                or identity.entity_type != getattr(assertion, endpoint + "_type")
            ):
                raise ValueError("Endpoint does not match curated registry")
            node("Entity", entity_id, asdict(identity))
        p = assertion.provenance
        if (
            not p.passage_id.startswith(p.source_id + ":")
            or p.document_id != "document:" + p.source_id
        ):
            raise ValueError("Invalid provenance binding")
        properties = {
            "claim_id": assertion.claim_id,
            "predicate": assertion.predicate,
            "basis": assertion.basis,
            "provenance_version": assertion.provenance_version,
            "source_sha256": p.source_sha256,
            "passage_text_sha256": p.passage_text_sha256,
        }
        for name, span in (
            ("subject", assertion.subject_mention),
            ("object", assertion.object_mention),
            ("evidence", p.evidence),
            ("attribution", p.attribution),
        ):
            if span is not None:
                if (
                    span.start < 0
                    or span.end <= span.start
                    or span.end - span.start != len(span.text)
                ):
                    raise ValueError("Invalid stored span")
                properties.update(
                    {name + "_" + key: value for key, value in asdict(span).items()}
                )
        decision = checked.reviews[assertion.claim_id][-1]
        properties.update(
            {
                "review_" + key: value
                for key, value in asdict(decision).items()
                if key != "checks"
            }
        )
        properties.update(
            {
                "review_check_" + key: value
                for key, value in asdict(decision.checks).items()
            }
        )
        node("Claim", assertion.claim_id, properties)
        node(
            "Passage",
            p.passage_id,
            {
                "passage_id": p.passage_id,
                "document_id": p.document_id,
                "source_id": p.source_id,
                "text_sha256": p.passage_text_sha256,
                "reference": p.reference,
                "section": p.section,
                "page": p.page,
            },
        )
        node(
            "Source",
            p.source_id,
            {
                "source_id": p.source_id,
                "source_sha256": p.source_sha256,
                "source_url": p.source_url,
            },
        )
        edge("SUBJECT_OF", "Entity", assertion.subject_id, "Claim", assertion.claim_id)
        edge("OBJECT", "Claim", assertion.claim_id, "Entity", assertion.object_id)
        edge("SUPPORTED_BY", "Claim", assertion.claim_id, "Passage", p.passage_id)
    for passage in nodes["Passage"].values():
        edge(
            "FROM_SOURCE",
            "Passage",
            passage["id"],
            "Source",
            passage["properties"]["source_id"],
        )
    for link in ledger.active_links():
        checked.add_link(link)
        left, right = sorted((link.left_claim_id, link.right_claim_id))
        edge(
            link.kind.upper(),
            "Claim",
            left,
            "Claim",
            right,
            {
                "reviewer_id": link.reviewer_id,
                "reviewed_at": link.reviewed_at,
                "rationale": link.rationale,
            },
        )
    return {
        "schema_version": GRAPH_SCHEMA_VERSION,
        "nodes": {
            label: sorted(rows.values(), key=lambda row: row["id"])
            for label, rows in nodes.items()
        },
        "relationships": sorted(
            edges, key=lambda row: (row["type"], row["start_id"], row["end_id"])
        ),
    }
