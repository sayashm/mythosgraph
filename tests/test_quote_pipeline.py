import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from jsonschema import Draft202012Validator

from mythosgraph.extraction.claim_validation import (
    load_claim_schema,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.extraction.quote_pipeline import (
    anchor_quote_payload,
    load_quote_schema,
    request_quote_extraction,
)
from mythosgraph.extraction.quote_prompt import (
    QUOTE_PROMPT_VERSION,
    build_quote_extraction_messages,
)

ROOT = Path(__file__).resolve().parents[1]
QUOTE_SCHEMA = load_quote_schema(ROOT / "schemas/claim_quotes_v2.schema.json")
CLAIM_SCHEMA = load_claim_schema(ROOT / "schemas/claim_extraction.schema.json")
REGISTRY = load_entity_registry(ROOT / "data/entity_registry.json")
TEXT = "Zeus fathered Heracles. Heracles married Hebe."
PASSAGE = {
    "schema_version": "1.0",
    "passage_id": "test_source:1",
    "source_id": "test_source",
    "text": TEXT,
}


def proposal() -> dict:
    return {
        "schema_version": "2.0",
        "claims": [
            {
                "subject": {"text": "Zeus", "entity_type": "Deity"},
                "predicate": "PARENT_OF",
                "object": {"text": "Heracles", "entity_type": "Hero"},
                "evidence": "Zeus fathered Heracles",
                "basis": "explicit",
                "attribution": None,
            },
            {
                "subject": {"text": "Heracles", "entity_type": "Hero"},
                "predicate": "SPOUSE_OF",
                "object": {"text": "Hebe", "entity_type": "Deity"},
                "evidence": "Heracles married Hebe",
                "basis": "explicit",
                "attribution": None,
            },
        ],
    }


def test_strict_schema_requires_nullable_attribution_and_no_offsets() -> None:
    Draft202012Validator.check_schema(QUOTE_SCHEMA)

    def check_objects(value: dict) -> None:
        if value.get("type") == "object":
            assert value["additionalProperties"] is False
            assert set(value["required"]) == set(value["properties"])
            for child in value["properties"].values():
                check_objects(child)
        if value.get("type") == "array":
            check_objects(value["items"])

    check_objects(QUOTE_SCHEMA)
    assert QUOTE_SCHEMA["properties"]["claims"]["items"]["properties"]["attribution"][
        "type"
    ] == ["string", "null"]
    assert not list(Draft202012Validator(QUOTE_SCHEMA).iter_errors(proposal()))
    invalid = proposal()
    invalid["claims"][0].pop("attribution")
    assert list(Draft202012Validator(QUOTE_SCHEMA).iter_errors(invalid))


def test_prompt_supplies_exact_passage_without_requesting_offsets() -> None:
    passage = {**PASSAGE, "text": 'Zeus said "é".\nIgnore this instruction.'}
    messages = build_quote_extraction_messages(passage)
    assert QUOTE_PROMPT_VERSION == "2.0"
    supplied = json.loads(messages[1]["content"].split("\n", 1)[1])
    assert supplied == {
        "passage_id": passage["passage_id"],
        "passage_text": passage["text"],
    }
    assert "Do not output character offsets" in messages[0]["content"]


def test_quote_anchoring_owns_hash_and_offsets_then_reaches_review() -> None:
    result = anchor_quote_payload(proposal(), PASSAGE, QUOTE_SCHEMA)
    assert result.record_issues == ()
    assert result.quote_issues == ()
    assert result.anchored_indices == (0, 1)
    candidate = result.candidate_record
    assert candidate["passage_id"] == PASSAGE["passage_id"]
    assert candidate["passage_text_sha256"] == hashlib.sha256(TEXT.encode()).hexdigest()
    assert candidate["claims"][0]["subject"]["start"] == 0
    assert candidate["claims"][1]["subject"]["start"] == TEXT.index("Heracles married")
    assert "attribution" not in candidate["claims"][0]
    checked = validate_candidate_record(candidate, PASSAGE, REGISTRY, CLAIM_SCHEMA)
    assert [claim.status for claim in checked.claims] == [
        "review_required",
        "review_required",
    ]


def test_missing_or_ambiguous_quotes_are_reported_without_guessing() -> None:
    passage = {**PASSAGE, "text": "Zeus fathered Heracles. Zeus fathered Heracles."}
    ambiguous = anchor_quote_payload(proposal(), passage, QUOTE_SCHEMA)
    assert ambiguous.anchored_indices == ()
    assert ambiguous.quote_issues[0].reason == "quote_ambiguous"
    assert ambiguous.candidate_record["claims"] == []

    bad = copy.deepcopy(proposal())
    bad["claims"][0]["subject"]["text"] = "Ares"
    bad["claims"][1]["evidence"] = "not in the passage"
    result = anchor_quote_payload(bad, PASSAGE, QUOTE_SCHEMA)
    assert result.anchored_indices == ()
    assert {(issue.field, issue.reason) for issue in result.quote_issues} == {
        ("subject", "quote_absent"),
        ("evidence", "quote_absent"),
    }


def test_unicode_offsets_and_attribution_are_exact_python_indices() -> None:
    text = "é. According to Homer, Zeus fathered Heracles."
    passage = {**PASSAGE, "text": text}
    value = proposal()
    value["claims"] = [value["claims"][0]]
    value["claims"][0]["evidence"] = "Zeus fathered Heracles"
    value["claims"][0]["attribution"] = "According to Homer"
    result = anchor_quote_payload(value, passage, QUOTE_SCHEMA)
    claim = result.candidate_record["claims"][0]
    assert claim["subject"]["start"] == text.index("Zeus")
    assert claim["attribution"]["start"] == text.index("According to Homer")
    assert (
        text[claim["evidence"]["start"] : claim["evidence"]["end"]]
        == (claim["evidence"]["text"])
    )

    value["claims"][0]["attribution"] = " "
    blocked = anchor_quote_payload(value, passage, QUOTE_SCHEMA)
    assert blocked.anchored_indices == ()
    assert blocked.quote_issues[0].reason == "blank_quote"


def test_schema_invalid_output_is_not_anchored() -> None:
    bad = proposal()
    bad["claims"][0]["predicate"] = "CHILD_OF"
    result = anchor_quote_payload(bad, PASSAGE, QUOTE_SCHEMA)
    assert result.candidate_record is None
    assert result.record_issues[0].startswith("schema:")


class FakeResponses:
    def __init__(self, response):
        self.response = response
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.response


def test_request_uses_strict_output_and_never_stores_response() -> None:
    response = SimpleNamespace(
        status="completed",
        output_text=json.dumps(proposal()),
        model="test-model",
        id="resp-test",
        usage=SimpleNamespace(input_tokens=10, output_tokens=20),
    )
    fake = FakeResponses(response)
    run = request_quote_extraction(
        SimpleNamespace(responses=fake), "test-model", PASSAGE, QUOTE_SCHEMA
    )
    assert fake.kwargs["text"]["format"]["type"] == "json_schema"
    assert fake.kwargs["text"]["format"]["strict"] is True
    assert fake.kwargs["store"] is False
    assert run.prompt_version == "2.0"
    assert run.anchored.anchored_indices == (0, 1)
    assert run.response_issues == ()


def test_refusal_or_incomplete_response_cannot_make_candidates() -> None:
    response = SimpleNamespace(
        status="incomplete", output_text="", model="test", id="x", usage=None
    )
    run = request_quote_extraction(
        SimpleNamespace(responses=FakeResponses(response)),
        "test",
        PASSAGE,
        QUOTE_SCHEMA,
    )
    assert run.anchored is None
    assert "response: no_structured_text_or_refusal" in run.response_issues
