"""Fail-closed mechanical checks for source-backed claim candidates."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator

from mythosgraph.extraction.entity_resolution import EntityRegistry

SYMMETRIC_PREDICATES = frozenset({"SIBLING_OF", "SPOUSE_OF"})


@dataclass(frozen=True, slots=True)
class ClaimCheck:
    index: int
    status: Literal["blocked", "review_required"]
    issues: tuple[str, ...]
    review_flags: tuple[str, ...]
    subject_id: str | None
    object_id: str | None


@dataclass(frozen=True, slots=True)
class RecordCheck:
    passage_id: str | None
    record_issues: tuple[str, ...]
    claims: tuple[ClaimCheck, ...]


@dataclass(frozen=True, slots=True)
class RepairProposal:
    """Exact-quote offset suggestions, never an accepted claim."""

    candidate: dict[str, Any] | None
    changed_fields: tuple[str, ...]
    unresolved_fields: tuple[str, ...]


def load_claim_schema(path: Path) -> dict[str, Any]:
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def _span_issue(span: dict[str, Any], text: str, field: str) -> str | None:
    start, end = span["start"], span["end"]
    if not 0 <= start < end <= len(text):
        return f"{field}: invalid_offsets"
    if text[start:end] != span["text"]:
        return f"{field}: text_mismatch"
    return None


def _dedupe_key(
    passage_id: str,
    claim: dict[str, Any],
    subject_id: str,
    object_id: str,
) -> tuple[str, str, str, str, tuple[int, int] | None]:
    predicate = claim["predicate"]
    if predicate in SYMMETRIC_PREDICATES:
        subject_id, object_id = sorted((subject_id, object_id))
    attribution = claim.get("attribution")
    attribution_span = (
        (attribution["start"], attribution["end"]) if attribution else None
    )
    return passage_id, predicate, subject_id, object_id, attribution_span


def validate_candidate_record(
    payload: Any,
    passage: dict[str, Any] | None,
    registry: EntityRegistry,
    schema: dict[str, Any],
    *,
    seen_keys: set[tuple[str, str, str, str, tuple[int, int] | None]] | None = None,
) -> RecordCheck:
    """Check syntax, exact provenance, types, IDs, and same-passage duplicates.

    A clean candidate is only ready for semantic review. This function never
    marks a claim accepted or repairs model output in place.
    """
    if not isinstance(payload, dict):
        return RecordCheck(None, ("record: not_an_object",), ())
    passage_id = payload.get("passage_id")
    validator = Draft202012Validator(schema)
    schema_errors = sorted(
        validator.iter_errors(payload), key=lambda error: tuple(map(str, error.path))
    )
    if schema_errors:
        return RecordCheck(
            passage_id if isinstance(passage_id, str) else None,
            tuple(f"schema: {error.message}" for error in schema_errors),
            (),
        )
    if passage is None or passage_id != passage.get("passage_id"):
        return RecordCheck(passage_id, ("record: unknown_or_mismatched_passage",), ())
    text = passage.get("text")
    source_id = passage.get("source_id")
    if (
        passage.get("schema_version") != "1.0"
        or not isinstance(text, str)
        or not isinstance(source_id, str)
        or not passage_id.startswith(source_id + ":")
    ):
        return RecordCheck(passage_id, ("record: invalid_canonical_passage",), ())
    expected_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if payload["passage_text_sha256"] != expected_hash:
        return RecordCheck(passage_id, ("record: passage_hash_mismatch",), ())

    seen = seen_keys if seen_keys is not None else set()
    checks: list[ClaimCheck] = []
    for index, claim in enumerate(payload["claims"]):
        issues: list[str] = []
        flags = ["semantic_evidence_review_required"]
        for field in ("subject", "object", "evidence", "attribution"):
            if field in claim:
                issue = _span_issue(claim[field], text, field)
                if issue:
                    issues.append(issue)

        resolutions = {}
        for field in ("subject", "object"):
            mention = claim[field]
            if mention["entity_type"] is None:
                flags.append(f"{field}_type_review_required")
            resolution = registry.resolve(
                mention["text"],
                passage_id=passage_id,
                type_hint=mention["entity_type"],
            )
            resolutions[field] = resolution
            if resolution.status != "resolved":
                issues.append(f"{field}: {resolution.status} ({resolution.reason})")

        subject_id = resolutions["subject"].entity_id
        object_id = resolutions["object"].entity_id
        if subject_id and subject_id == object_id:
            issues.append("relation: self_relation")
        if "attribution" in claim:
            flags.append("attribution_review_required")

        if not issues and subject_id and object_id:
            key = _dedupe_key(passage_id, claim, subject_id, object_id)
            if key in seen:
                issues.append("relation: duplicate_in_passage")
            else:
                seen.add(key)

        checks.append(
            ClaimCheck(
                index=index,
                status="blocked" if issues else "review_required",
                issues=tuple(issues),
                review_flags=tuple(flags),
                subject_id=subject_id,
                object_id=object_id,
            )
        )

    return RecordCheck(passage_id, (), tuple(checks))


def _occurrences(text: str, quote: str) -> list[int]:
    positions = []
    start = 0
    while quote:
        index = text.find(quote, start)
        if index < 0:
            break
        positions.append(index)
        start = index + 1
    return positions


def propose_unique_span_repairs(
    claim: dict[str, Any], passage_text: str
) -> RepairProposal:
    """Suggest exact offsets only when the quote has one safe placement.

    Evidence is anchored first. A repeated name may be anchored inside that
    evidence only if it occurs exactly once there. No nearest-offset guessing.
    """
    candidate = copy.deepcopy(claim)
    changed: list[str] = []
    unresolved: list[str] = []
    evidence_anchor: tuple[int, int] | None = None

    for field in ("evidence", "subject", "object", "attribution"):
        if field not in candidate:
            continue
        span = candidate[field]
        if _span_issue(span, passage_text, field) is None:
            position = span["start"]
        else:
            positions = _occurrences(passage_text, span["text"])
            if len(positions) > 1 and evidence_anchor and field != "evidence":
                positions = [
                    pos
                    for pos in positions
                    if evidence_anchor[0] <= pos
                    and pos + len(span["text"]) <= evidence_anchor[1]
                ]
            if len(positions) != 1:
                unresolved.append(field)
                continue
            position = positions[0]
            span["start"] = position
            span["end"] = position + len(span["text"])
            changed.append(field)
        if field == "evidence":
            evidence_anchor = (position, position + len(span["text"]))

    return RepairProposal(
        candidate if not unresolved else None,
        tuple(changed),
        tuple(unresolved),
    )
