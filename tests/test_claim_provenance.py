import copy
import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from mythosgraph.extraction.claim_validation import load_claim_schema
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.extraction.provenance import (
    AccountLink,
    ClaimLedger,
    ReviewDecision,
    SemanticChecks,
    review_candidate,
)
from mythosgraph.ingestion.schema import Document, Passage, load_source_manifest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = load_claim_schema(ROOT / "schemas/claim_extraction.schema.json")
REGISTRY = load_entity_registry(ROOT / "data/entity_registry.json")
SOURCES = load_source_manifest(ROOT / "data/sources.json")
SOURCE = SOURCES["hesiod_theogony_perseus_xml"]
TIME = "2026-11-01T12:00:00+00:00"
ALL_TRUE = SemanticChecks(True, True, True, True, True)


def candidate(
    source=SOURCE,
    *,
    locator: str,
    text: str,
    subject: str,
    object_name: str = "Heracles",
    predicate: str = "PARENT_OF",
    attribution: str | None = None,
):
    passage = Passage.create(
        Document.from_source(source), locator, f"Test {locator}", text
    ).to_record()

    def span(quote: str, entity_type: str | None = None):
        start = text.index(quote)
        value = {"text": quote, "start": start, "end": start + len(quote)}
        if entity_type is not None:
            value["entity_type"] = entity_type
        return value

    claim = {
        "subject": span(
            subject, REGISTRY.identities[f"entity:{subject.lower()}"].entity_type
        ),
        "predicate": predicate,
        "object": span(
            object_name,
            REGISTRY.identities[f"entity:{object_name.lower()}"].entity_type,
        ),
        "evidence": span(text),
        "basis": "explicit",
    }
    if attribution:
        claim["attribution"] = span(attribution)
    payload = {
        "schema_version": "1.0",
        "passage_id": passage["passage_id"],
        "passage_text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "claims": [claim],
    }
    return payload, passage


def approved(reason: str = "The wording directly states the relationship"):
    return ReviewDecision("accepted", "reviewer-1", TIME, reason, ALL_TRUE)


def test_source_scoped_claims_preserve_alternative_parentage() -> None:
    first, first_passage = candidate(
        locator="synthetic-a",
        text="One account says Zeus fathered Heracles.",
        subject="Zeus",
        attribution="One account",
    )
    second, second_passage = candidate(
        locator="synthetic-b",
        text="Another account says Poseidon fathered Heracles.",
        subject="Poseidon",
        attribution="Another account",
    )
    left = review_candidate(
        first, 0, first_passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    right = review_candidate(
        second, 0, second_passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    assert left.assertion.claim_id != right.assertion.claim_id
    assert left.assertion.provenance.source_sha256 == SOURCE.sha256
    assert left.assertion.provenance.evidence.text == first_passage["text"]
    assert left.assertion.provenance.attribution.text == "One account"

    ledger = ClaimLedger()
    ledger.add_review(left)
    ledger.add_review(right)
    assert ledger.links == []
    ledger.add_link(
        AccountLink(
            left.assertion.claim_id,
            right.assertion.claim_id,
            "alternative_account",
            "reviewer-1",
            TIME,
            "These sources give different named fathers for Heracles",
        )
    )
    assert len(ledger.accepted_claims()) == 2
    assert len(ledger.active_links()) == 1


def test_source_and_passage_changes_create_distinct_assertion_ids() -> None:
    payload, passage = candidate(
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    first = review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
    second_source = SOURCES["pseudo_apollodorus_library_frazer_1921_xml"]
    second_payload, second_passage = candidate(
        second_source,
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    second = review_candidate(
        second_payload, 0, second_passage, second_source, REGISTRY, SCHEMA, approved()
    )
    assert first.assertion.claim_id != second.assertion.claim_id
    assert first.assertion.subject_id == second.assertion.subject_id
    assert first.assertion.object_id == second.assertion.object_id
    ledger = ClaimLedger()
    ledger.add_review(first)
    ledger.add_review(second)
    assert len(ledger.accepted_claims()) == 2


def test_approval_requires_semantic_attestation_and_valid_spans() -> None:
    payload, passage = candidate(
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    incomplete = ReviewDecision(
        "accepted",
        "reviewer-1",
        TIME,
        "Direction is uncertain",
        replace(ALL_TRUE, direction_correct=False),
    )
    with pytest.raises(ValueError, match="all semantic checks"):
        review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, incomplete)

    broken = copy.deepcopy(payload)
    broken["claims"][0]["evidence"]["start"] += 1
    with pytest.raises(ValueError, match="Candidate is blocked"):
        review_candidate(broken, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())

    wrong_source = SOURCES["pseudo_apollodorus_library_frazer_1921_xml"]
    with pytest.raises(ValueError, match="do not match"):
        review_candidate(
            payload, 0, passage, wrong_source, REGISTRY, SCHEMA, approved()
        )


def test_review_history_retains_rejection_and_deactivates_account_link() -> None:
    first, first_passage = candidate(
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    second, second_passage = candidate(
        locator="synthetic-b",
        text="Poseidon fathered Heracles.",
        subject="Poseidon",
    )
    left = review_candidate(
        first, 0, first_passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    right = review_candidate(
        second, 0, second_passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger = ClaimLedger()
    ledger.add_review(left)
    ledger.add_review(right)
    link = AccountLink(
        left.assertion.claim_id,
        right.assertion.claim_id,
        "contradicts",
        "reviewer-1",
        TIME,
        "Both accounts claim an incompatible named father",
    )
    ledger.add_link(link)
    rejection = ReviewDecision(
        "rejected",
        "reviewer-2",
        "2026-11-02T12:00:00+00:00",
        "Second review found the statement unsupported",
    )
    ledger.add_review(replace(right, decision=rejection))
    assert ledger.status(right.assertion.claim_id) == "rejected"
    assert len(ledger.reviews[right.assertion.claim_id]) == 2
    assert len(ledger.accepted_claims()) == 1
    assert ledger.active_links() == ()
    assert ledger.links == [link]


def test_symmetric_pair_has_one_id_when_mentions_are_reversed() -> None:
    payload, passage = candidate(
        locator="synthetic-spouse",
        text="Hera married Zeus.",
        subject="Hera",
        object_name="Zeus",
        predicate="SPOUSE_OF",
    )
    forward = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    reverse_payload = copy.deepcopy(payload)
    reverse_claim = reverse_payload["claims"][0]
    reverse_claim["subject"], reverse_claim["object"] = (
        reverse_claim["object"],
        reverse_claim["subject"],
    )
    reverse = review_candidate(
        reverse_payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    assert forward.assertion.claim_id == reverse.assertion.claim_id


def test_link_requires_reviewed_distinct_claims() -> None:
    ledger = ClaimLedger()
    with pytest.raises(ValueError, match="two accepted"):
        ledger.add_link(
            AccountLink(
                "claim:one", "claim:two", "contradicts", "reviewer-1", TIME, "reason"
            )
        )


def test_same_passage_duplicate_is_blocked_without_collapsing_other_sources() -> None:
    payload, passage = candidate(
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    first = review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
    second_payload = copy.deepcopy(payload)
    words = "fathered Heracles"
    start = passage["text"].index(words)
    second_payload["claims"][0]["evidence"] = {
        "text": words,
        "start": start,
        "end": start + len(words),
    }
    second = review_candidate(
        second_payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    assert first.assertion.claim_id != second.assertion.claim_id
    ledger = ClaimLedger()
    ledger.add_review(first)
    with pytest.raises(ValueError, match="Duplicate assertion"):
        ledger.add_review(second)
    assert len(ledger.accepted_claims()) == 1


def test_ledger_rejects_tampered_id_and_out_of_order_review() -> None:
    payload, passage = candidate(
        locator="synthetic-a",
        text="Zeus fathered Heracles.",
        subject="Zeus",
    )
    reviewed = review_candidate(
        payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved()
    )
    ledger = ClaimLedger()
    with pytest.raises(ValueError, match="Claim ID does not match"):
        ledger.add_review(
            replace(
                reviewed, assertion=replace(reviewed.assertion, claim_id="claim:bad")
            )
        )
    ledger.add_review(reviewed)
    earlier = ReviewDecision(
        "rejected",
        "reviewer-2",
        "2026-10-31T12:00:00+00:00",
        "Correction entered with an earlier timestamp",
    )
    with pytest.raises(ValueError, match="must follow"):
        ledger.add_review(replace(reviewed, decision=earlier))
    assert ledger.status(reviewed.assertion.claim_id) == "accepted"
