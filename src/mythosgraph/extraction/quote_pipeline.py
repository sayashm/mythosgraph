"""Strict quote-only model output anchored to canonical passage text."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from mythosgraph.extraction.quote_prompt import (
    QUOTE_PROMPT_VERSION,
    build_quote_extraction_messages,
)


@dataclass(frozen=True, slots=True)
class QuoteIssue:
    claim_index: int
    field: str
    reason: str


@dataclass(frozen=True, slots=True)
class AnchoredQuotes:
    """Pipeline-owned v1 candidates plus a trace of rejected v2 proposals."""

    candidate_record: dict[str, Any] | None
    anchored_indices: tuple[int, ...]
    quote_issues: tuple[QuoteIssue, ...]
    record_issues: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class QuoteModelRun:
    prompt_version: str
    model_requested: str
    model_returned: str | None
    response_id: str | None
    response_status: str | None
    input_tokens: int
    output_tokens: int
    raw_output: str
    model_payload: dict[str, Any] | None
    anchored: AnchoredQuotes | None
    response_issues: tuple[str, ...]


def load_quote_schema(path: Path) -> dict[str, Any]:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def strict_quote_format(schema: dict[str, Any]) -> dict[str, Any]:
    """Responses API text.format for the quote-only schema."""
    return {
        "type": "json_schema",
        "name": "mythosgraph_claim_quotes_v2",
        "schema": schema,
        "strict": True,
    }


def _positions(text: str, quote: str) -> list[int]:
    if not quote.strip():
        return []
    found = []
    start = 0
    while (position := text.find(quote, start)) >= 0:
        found.append(position)
        start = position + 1
    return found


def _anchor(
    passage_text: str,
    quote: str,
    *,
    evidence_range: tuple[int, int] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    if not quote.strip():
        return None, "blank_quote"
    positions = _positions(passage_text, quote)
    if not positions:
        return None, "quote_absent"
    if evidence_range:
        inside = [
            position
            for position in positions
            if evidence_range[0] <= position
            and position + len(quote) <= evidence_range[1]
        ]
        if len(inside) == 1:
            positions = inside
    if len(positions) != 1:
        return None, "quote_ambiguous"
    start = positions[0]
    return {"text": quote, "start": start, "end": start + len(quote)}, None


def anchor_quote_payload(
    payload: Any,
    passage: dict[str, Any],
    quote_schema: dict[str, Any],
) -> AnchoredQuotes:
    """Convert valid quote proposals to exact-span v1 candidates.

    Missing or ambiguous quotes block only their proposal; nothing is guessed.
    The returned candidate record still needs Task 5.7 and human review.
    """
    if not isinstance(payload, dict):
        return AnchoredQuotes(None, (), (), ("model_output: not_an_object",))
    errors = sorted(
        Draft202012Validator(quote_schema).iter_errors(payload),
        key=lambda error: tuple(map(str, error.path)),
    )
    if errors:
        return AnchoredQuotes(
            None,
            (),
            (),
            tuple(f"schema: {error.message}" for error in errors),
        )
    if (
        passage.get("schema_version") != "1.0"
        or not isinstance(passage.get("passage_id"), str)
        or not passage["passage_id"].strip()
        or not isinstance(passage.get("source_id"), str)
        or not passage["source_id"].strip()
        or not passage["passage_id"].startswith(passage["source_id"] + ":")
        or not isinstance(passage.get("text"), str)
        or not passage["text"].strip()
    ):
        return AnchoredQuotes(None, (), (), ("passage: invalid_record",))

    passage_text = passage["text"]
    claims = []
    anchored_indices = []
    quote_issues = []
    for index, proposal in enumerate(payload["claims"]):
        evidence, problem = _anchor(passage_text, proposal["evidence"])
        if problem:
            quote_issues.append(QuoteIssue(index, "evidence", problem))
            continue
        evidence_range = (evidence["start"], evidence["end"])
        spans = {"evidence": evidence}
        problems = []
        for field in ("subject", "object"):
            mention = proposal[field]
            span, problem = _anchor(
                passage_text, mention["text"], evidence_range=evidence_range
            )
            if problem:
                problems.append(QuoteIssue(index, field, problem))
            else:
                spans[field] = {**span, "entity_type": mention["entity_type"]}
        if proposal["attribution"] is not None:
            attribution, problem = _anchor(
                passage_text, proposal["attribution"], evidence_range=evidence_range
            )
            if problem:
                problems.append(QuoteIssue(index, "attribution", problem))
            else:
                spans["attribution"] = attribution
        if problems:
            quote_issues.extend(problems)
            continue
        claims.append(
            {
                "subject": spans["subject"],
                "predicate": proposal["predicate"],
                "object": spans["object"],
                "evidence": spans["evidence"],
                "basis": proposal["basis"],
                **(
                    {"attribution": spans["attribution"]}
                    if "attribution" in spans
                    else {}
                ),
            }
        )
        anchored_indices.append(index)

    return AnchoredQuotes(
        candidate_record={
            "schema_version": "1.0",
            "passage_id": passage["passage_id"],
            "passage_text_sha256": hashlib.sha256(
                passage_text.encode("utf-8")
            ).hexdigest(),
            "claims": claims,
        },
        anchored_indices=tuple(anchored_indices),
        quote_issues=tuple(quote_issues),
        record_issues=(),
    )


def request_quote_extraction(
    client: Any,
    model: str,
    passage: dict[str, Any],
    quote_schema: dict[str, Any],
    *,
    max_output_tokens: int = 4000,
) -> QuoteModelRun:
    """Call the Responses API with strict JSON and anchor returned quotes."""
    messages = build_quote_extraction_messages(passage)
    response = client.responses.create(
        model=model,
        instructions=messages[0]["content"],
        input=messages[1]["content"],
        text={"format": strict_quote_format(quote_schema)},
        reasoning={"effort": "none"},
        max_output_tokens=max_output_tokens,
        store=False,
    )
    status = getattr(response, "status", None)
    raw_output = getattr(response, "output_text", "") or ""
    issues = []
    if status != "completed":
        issues.append(f"response: status_{status}")
    if not raw_output:
        issues.append("response: no_structured_text_or_refusal")
    payload = None
    anchored = None
    if not issues:
        try:
            payload = json.loads(raw_output)
        except json.JSONDecodeError as error:
            issues.append(f"response: invalid_json ({error.msg})")
        else:
            anchored = anchor_quote_payload(payload, passage, quote_schema)
            if anchored.record_issues:
                issues.extend(anchored.record_issues)
    usage = getattr(response, "usage", None)
    return QuoteModelRun(
        prompt_version=QUOTE_PROMPT_VERSION,
        model_requested=model,
        model_returned=getattr(response, "model", None),
        response_id=getattr(response, "id", None),
        response_status=status,
        input_tokens=getattr(usage, "input_tokens", 0) if usage else 0,
        output_tokens=getattr(usage, "output_tokens", 0) if usage else 0,
        raw_output=raw_output,
        model_payload=payload if isinstance(payload, dict) else None,
        anchored=anchored,
        response_issues=tuple(issues),
    )
