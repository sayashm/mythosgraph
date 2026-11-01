import copy
import hashlib
from pathlib import Path

from mythosgraph.extraction.claim_validation import (
    load_claim_schema,
    propose_unique_span_repairs,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import load_entity_registry

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = load_claim_schema(ROOT / "schemas/claim_extraction.schema.json")
REGISTRY = load_entity_registry(ROOT / "data/entity_registry.json")
TEXT = "Heracles, son of Zeus. Heracles married Hebe."
PASSAGE = {
    "schema_version": "1.0",
    "passage_id": "test_source:1",
    "source_id": "test_source",
    "text": TEXT,
}


def span(quote: str, *, occurrence: int = 0, kind: str | None = None) -> dict:
    start = -1
    for _ in range(occurrence + 1):
        start = TEXT.index(quote, start + 1)
    value = {"text": quote, "start": start, "end": start + len(quote)}
    if kind is not None:
        value["entity_type"] = kind
    return value


def payload() -> dict:
    return {
        "schema_version": "1.0",
        "passage_id": PASSAGE["passage_id"],
        "passage_text_sha256": hashlib.sha256(TEXT.encode()).hexdigest(),
        "claims": [
            {
                "subject": span("Zeus", kind="Deity"),
                "predicate": "PARENT_OF",
                "object": span("Heracles", kind="Hero"),
                "evidence": span("Heracles, son of Zeus"),
                "basis": "explicit",
            },
            {
                "subject": span("Heracles", occurrence=1, kind="Hero"),
                "predicate": "SPOUSE_OF",
                "object": span("Hebe", kind="Deity"),
                "evidence": span("Heracles married Hebe"),
                "basis": "explicit",
            },
        ],
    }


def check(value: dict):
    return validate_candidate_record(value, PASSAGE, REGISTRY, SCHEMA)


def test_exact_candidates_are_review_required_not_automatically_accepted() -> None:
    result = check(payload())
    assert result.record_issues == ()
    assert [claim.status for claim in result.claims] == [
        "review_required",
        "review_required",
    ]
    assert result.claims[0].subject_id == "entity:zeus"
    assert result.claims[0].object_id == "entity:heracles"


def test_hash_schema_and_span_fail_closed() -> None:
    wrong_hash = payload()
    wrong_hash["passage_text_sha256"] = "0" * 64
    assert check(wrong_hash).record_issues == ("record: passage_hash_mismatch",)

    wrong_predicate = payload()
    wrong_predicate["claims"][0]["predicate"] = "CHILD_OF"
    assert check(wrong_predicate).record_issues[0].startswith("schema:")

    wrong_span = payload()
    wrong_span["claims"][0]["evidence"]["start"] += 1
    assert "evidence: text_mismatch" in check(wrong_span).claims[0].issues


def test_type_identity_and_self_relation_fail_closed() -> None:
    wrong_type = payload()
    wrong_type["claims"][0]["subject"]["entity_type"] = "Person"
    assert any(
        "type hint conflicts" in issue for issue in check(wrong_type).claims[0].issues
    )

    unknown = payload()
    unknown["claims"][0]["subject"]["text"] = "Ares"
    assert any("unknown" in issue for issue in check(unknown).claims[0].issues)

    self_relation = payload()
    self_relation["claims"][0]["subject"] = span("Heracles", kind="Hero")
    assert "relation: self_relation" in check(self_relation).claims[0].issues


def test_symmetric_reverse_pair_is_duplicate_in_same_passage() -> None:
    value = payload()
    reverse = copy.deepcopy(value["claims"][1])
    reverse["subject"], reverse["object"] = reverse["object"], reverse["subject"]
    value["claims"].append(reverse)
    result = check(value)
    assert result.claims[1].status == "review_required"
    assert "relation: duplicate_in_passage" in result.claims[2].issues


def test_unique_quote_repair_is_only_a_suggestion() -> None:
    claim = payload()["claims"][0]
    for field in ("subject", "object", "evidence"):
        claim[field]["start"] += 2
    proposal = propose_unique_span_repairs(claim, TEXT)
    assert proposal.candidate is not None
    assert set(proposal.changed_fields) == {"subject", "object", "evidence"}
    assert proposal.unresolved_fields == ()
    assert claim["evidence"]["start"] != proposal.candidate["evidence"]["start"]


def test_repeated_name_without_evidence_anchor_is_not_guessed() -> None:
    claim = payload()["claims"][1]
    claim["evidence"]["text"] = "not present"
    claim["subject"]["start"] = 0
    proposal = propose_unique_span_repairs(claim, TEXT)
    assert proposal.candidate is None
    assert "evidence" in proposal.unresolved_fields
    assert "subject" in proposal.unresolved_fields
