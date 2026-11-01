"""Source-scoped assertions, human review, and explicit account links.

This module models reviewed claims in memory. Persistence is Task 5.9.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime
from typing import Any, Literal

from mythosgraph.extraction.claim_validation import (
    SYMMETRIC_PREDICATES,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import EntityRegistry
from mythosgraph.ingestion.schema import (
    Document,
    PassageRecord,
    Source,
    validate_passage_records,
)

PROVENANCE_VERSION = "1.0"


@dataclass(frozen=True, slots=True)
class AnchoredSpan:
    text: str
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class ClaimProvenance:
    source_id: str
    source_sha256: str
    source_url: str
    document_id: str
    passage_id: str
    passage_text_sha256: str
    reference: str
    section: str | None
    page: int | None
    evidence: AnchoredSpan
    attribution: AnchoredSpan | None


@dataclass(frozen=True, slots=True)
class ClaimAssertion:
    claim_id: str
    provenance_version: str
    subject_id: str
    subject_type: str
    subject_mention: AnchoredSpan
    predicate: str
    object_id: str
    object_type: str
    object_mention: AnchoredSpan
    basis: Literal["explicit"]
    provenance: ClaimProvenance


@dataclass(frozen=True, slots=True)
class SemanticChecks:
    relation_supported: bool
    direction_correct: bool
    explicit_basis: bool
    identities_confirmed: bool
    attribution_correct: bool


@dataclass(frozen=True, slots=True)
class ReviewDecision:
    outcome: Literal["accepted", "rejected"]
    reviewer_id: str
    reviewed_at: str
    rationale: str
    checks: SemanticChecks | None = None


@dataclass(frozen=True, slots=True)
class ReviewedClaim:
    assertion: ClaimAssertion
    decision: ReviewDecision


@dataclass(frozen=True, slots=True)
class AccountLink:
    left_claim_id: str
    right_claim_id: str
    kind: Literal["alternative_account", "contradicts"]
    reviewer_id: str
    reviewed_at: str
    rationale: str


def _span(value: dict[str, Any]) -> AnchoredSpan:
    return AnchoredSpan(value["text"], value["start"], value["end"])


def _assertion_id(assertion: ClaimAssertion) -> str:
    identity = asdict(assertion)
    identity.pop("claim_id")
    canonical = json.dumps(
        identity, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return "claim:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _same_passage_key(assertion: ClaimAssertion) -> tuple[Any, ...]:
    provenance = assertion.provenance
    attribution = provenance.attribution
    return (
        provenance.source_id,
        provenance.source_sha256,
        provenance.passage_id,
        provenance.passage_text_sha256,
        assertion.predicate,
        assertion.subject_id,
        assertion.object_id,
        (attribution.start, attribution.end) if attribution else None,
    )


def _review_metadata(reviewer_id: str, reviewed_at: str, rationale: str) -> None:
    if not reviewer_id.strip() or not rationale.strip():
        raise ValueError("Human reviewer ID and rationale are required")
    try:
        timestamp = datetime.fromisoformat(reviewed_at)
    except ValueError as error:
        raise ValueError("Review time must be an ISO datetime") from error
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("Review time must include a timezone")


def _check_decision(decision: ReviewDecision) -> None:
    _review_metadata(decision.reviewer_id, decision.reviewed_at, decision.rationale)
    if decision.outcome not in ("accepted", "rejected"):
        raise ValueError("Unsupported review outcome")
    if decision.outcome == "accepted":
        if decision.checks is None or not all(
            value is True for value in asdict(decision.checks).values()
        ):
            raise ValueError("Acceptance requires all semantic checks")


def review_candidate(
    payload: dict[str, Any],
    claim_index: int,
    passage: PassageRecord,
    source: Source,
    registry: EntityRegistry,
    schema: dict[str, Any],
    decision: ReviewDecision,
) -> ReviewedClaim:
    """Revalidate a candidate and bind a human decision to exact provenance.

    The supplied passage and source must come from an audited canonical corpus.
    A blocked candidate cannot receive a semantic decision through this API.
    """
    _check_decision(decision)
    if passage.get("source_id") != source.source_id:
        raise ValueError("Passage and source do not match")
    validate_passage_records(
        [passage],
        expected_source_id=source.source_id,
        expected_document=Document.from_source(source),
    )
    result = validate_candidate_record(payload, passage, registry, schema)
    if result.record_issues:
        raise ValueError(f"Candidate record is blocked: {result.record_issues}")
    if not 0 <= claim_index < len(result.claims):
        raise IndexError("Claim index is out of range")
    check = result.claims[claim_index]
    if check.status != "review_required" or not check.subject_id or not check.object_id:
        raise ValueError(f"Candidate is blocked: {check.issues}")

    claim = payload["claims"][claim_index]
    subject_id, object_id = check.subject_id, check.object_id
    subject_mention, object_mention = _span(claim["subject"]), _span(claim["object"])
    if claim["predicate"] in SYMMETRIC_PREDICATES and subject_id > object_id:
        subject_id, object_id = object_id, subject_id
        subject_mention, object_mention = object_mention, subject_mention

    provenance = ClaimProvenance(
        source_id=source.source_id,
        source_sha256=source.sha256,
        source_url=source.source_url,
        document_id=passage["document_id"],
        passage_id=passage["passage_id"],
        passage_text_sha256=payload["passage_text_sha256"],
        reference=passage["reference"],
        section=passage["section"],
        page=passage["page"],
        evidence=_span(claim["evidence"]),
        attribution=_span(claim["attribution"]) if "attribution" in claim else None,
    )
    assertion = ClaimAssertion(
        claim_id="",
        provenance_version=PROVENANCE_VERSION,
        subject_id=subject_id,
        subject_type=registry.identities[subject_id].entity_type,
        subject_mention=subject_mention,
        predicate=claim["predicate"],
        object_id=object_id,
        object_type=registry.identities[object_id].entity_type,
        object_mention=object_mention,
        basis=claim["basis"],
        provenance=provenance,
    )
    return ReviewedClaim(
        replace(assertion, claim_id=_assertion_id(assertion)), decision
    )


@dataclass(slots=True)
class ClaimLedger:
    """Append-only review history keyed by source-scoped assertion IDs."""

    assertions: dict[str, ClaimAssertion] = field(default_factory=dict)
    reviews: dict[str, list[ReviewDecision]] = field(default_factory=dict)
    links: list[AccountLink] = field(default_factory=list)

    def add_review(self, reviewed: ReviewedClaim) -> None:
        _check_decision(reviewed.decision)
        claim_id = reviewed.assertion.claim_id
        if claim_id != _assertion_id(reviewed.assertion):
            raise ValueError("Claim ID does not match assertion content")
        existing = self.assertions.get(claim_id)
        if existing is not None and existing != reviewed.assertion:
            raise ValueError("Claim ID collision with different assertion")
        if existing is None and any(
            _same_passage_key(assertion) == _same_passage_key(reviewed.assertion)
            for assertion in self.assertions.values()
        ):
            raise ValueError("Duplicate assertion in one passage")
        self.assertions[claim_id] = reviewed.assertion
        history = self.reviews.setdefault(claim_id, [])
        if reviewed.decision not in history:
            if history and datetime.fromisoformat(
                reviewed.decision.reviewed_at
            ) <= datetime.fromisoformat(history[-1].reviewed_at):
                raise ValueError("New review must follow the previous review")
            history.append(reviewed.decision)

    def status(self, claim_id: str) -> Literal["accepted", "rejected"]:
        return self.reviews[claim_id][-1].outcome

    def accepted_claims(self) -> tuple[ClaimAssertion, ...]:
        return tuple(
            assertion
            for claim_id, assertion in self.assertions.items()
            if self.status(claim_id) == "accepted"
        )

    def add_link(self, link: AccountLink) -> None:
        _review_metadata(link.reviewer_id, link.reviewed_at, link.rationale)
        if link.kind not in ("alternative_account", "contradicts"):
            raise ValueError("Unsupported account link kind")
        if link.left_claim_id == link.right_claim_id:
            raise ValueError("A claim cannot link to itself")
        if any(
            claim_id not in self.reviews
            for claim_id in (link.left_claim_id, link.right_claim_id)
        ) or any(
            self.status(claim_id) != "accepted"
            for claim_id in (link.left_claim_id, link.right_claim_id)
        ):
            raise ValueError("Account links require two accepted claims")
        pair = frozenset((link.left_claim_id, link.right_claim_id))
        if any(
            existing.kind == link.kind
            and frozenset((existing.left_claim_id, existing.right_claim_id)) == pair
            for existing in self.links
        ):
            raise ValueError("Duplicate account link")
        self.links.append(link)

    def active_links(self) -> tuple[AccountLink, ...]:
        return tuple(
            link
            for link in self.links
            if self.status(link.left_claim_id) == "accepted"
            and self.status(link.right_claim_id) == "accepted"
        )
