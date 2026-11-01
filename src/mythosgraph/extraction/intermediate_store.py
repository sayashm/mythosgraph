"""Versioned, content-addressed local records for extraction and review."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from mythosgraph.extraction.claim_validation import RecordCheck
from mythosgraph.extraction.provenance import (
    AccountLink,
    AnchoredSpan,
    ClaimAssertion,
    ClaimLedger,
    ClaimProvenance,
    ReviewDecision,
    ReviewedClaim,
    SemanticChecks,
)
from mythosgraph.extraction.quote_pipeline import QuoteModelRun
from mythosgraph.extraction.quote_prompt import QUOTE_PROMPT_VERSION, SYSTEM_PROMPT
from mythosgraph.ingestion.schema import PassageRecord, Source

STORE_VERSION = "1.0"


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _file_digest(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


@dataclass(frozen=True, slots=True)
class ExtractionInputs:
    model_requested: str
    prompt_version: str
    prompt_sha256: str
    quote_schema_sha256: str
    candidate_schema_sha256: str
    registry_sha256: str
    source_manifest_sha256: str
    source_output_sha256: str
    source_id: str
    source_file_sha256: str
    passage_id: str
    passage_schema_version: str
    passage_text_sha256: str

    @property
    def input_key(self) -> str:
        return _digest(asdict(self))


def build_extraction_inputs(
    *,
    model: str,
    passage: PassageRecord,
    source: Source,
    quote_schema_path: Path,
    candidate_schema_path: Path,
    registry_path: Path,
    source_manifest_path: Path,
    source_output_path: Path,
) -> ExtractionInputs:
    """Bind one request to exact code, schema, registry, and corpus versions."""
    if not model.strip():
        raise ValueError("Model must be non-empty")
    if passage.get("source_id") != source.source_id:
        raise ValueError("Passage and source do not match")
    text = passage.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Passage text must be non-empty")
    if passage.get("schema_version") != "1.0":
        raise ValueError("Unsupported passage schema")
    return ExtractionInputs(
        model_requested=model,
        prompt_version=QUOTE_PROMPT_VERSION,
        prompt_sha256=hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
        quote_schema_sha256=_file_digest(quote_schema_path),
        candidate_schema_sha256=_file_digest(candidate_schema_path),
        registry_sha256=_file_digest(registry_path),
        source_manifest_sha256=_file_digest(source_manifest_path),
        source_output_sha256=_file_digest(source_output_path),
        source_id=source.source_id,
        source_file_sha256=source.sha256,
        passage_id=passage["passage_id"],
        passage_schema_version=passage["schema_version"],
        passage_text_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def build_run_record(
    inputs: ExtractionInputs,
    run: QuoteModelRun,
    mechanical: RecordCheck | None,
    *,
    recorded_at_utc: str,
) -> dict[str, Any]:
    """Separate model output, derived candidates, and validation results."""
    _timezone_datetime(recorded_at_utc)
    if run.model_requested != inputs.model_requested:
        raise ValueError("Run model does not match input version")
    if run.prompt_version != inputs.prompt_version:
        raise ValueError("Run prompt does not match input version")
    anchored = run.anchored
    candidate = anchored.candidate_record if anchored else None
    if candidate is not None:
        if (
            candidate.get("passage_id") != inputs.passage_id
            or candidate.get("passage_text_sha256") != inputs.passage_text_sha256
        ):
            raise ValueError("Anchored candidate does not match the input passage")
        if mechanical is None or mechanical.passage_id != inputs.passage_id:
            raise ValueError("Anchored candidate requires a mechanical check")
    elif mechanical is not None:
        raise ValueError("Mechanical check has no anchored candidate")
    return {
        "store_version": STORE_VERSION,
        "input_key": inputs.input_key,
        "inputs": asdict(inputs),
        "recorded_at_utc": recorded_at_utc,
        "model_run": asdict(run),
        "mechanical_check": asdict(mechanical) if mechanical else None,
        "review_state": "unreviewed",
    }


def _timezone_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Timestamp must be an ISO datetime") from error
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("Timestamp must include a timezone")
    return parsed


def _write_once(path: Path, payload: dict[str, Any]) -> Path:
    """Write one immutable JSON record atomically; identical repeats are safe."""
    content = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Existing record differs: {path}")
        return path
    descriptor, temporary = tempfile.mkstemp(prefix=".record-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Concurrent record differs: {path}") from None
    finally:
        os.unlink(temporary)
    return path


def _read_content_addressed(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or path.stem != _digest(payload):
        raise ValueError(f"Content digest mismatch: {path}")
    if payload.get("store_version") != STORE_VERSION:
        raise ValueError(f"Unsupported store version: {path}")
    return payload


class IntermediateStore:
    """Immutable extraction runs and append-only human review events."""

    def __init__(self, root: Path):
        self.root = root

    def save_run(self, record: dict[str, Any]) -> Path:
        if record.get("store_version") != STORE_VERSION:
            raise ValueError("Unsupported store version")
        inputs = ExtractionInputs(**record["inputs"])
        if record.get("input_key") != inputs.input_key:
            raise ValueError("Input key mismatch")
        path = self.root / "runs" / inputs.input_key / f"{_digest(record)}.json"
        return _write_once(path, record)

    def load_run(self, path: Path) -> dict[str, Any]:
        record = _read_content_addressed(path)
        inputs = ExtractionInputs(**record["inputs"])
        if (
            record.get("input_key") != inputs.input_key
            or path.parent.name != inputs.input_key
        ):
            raise ValueError("Run input key mismatch")
        return record

    def latest_run(self, inputs: ExtractionInputs) -> dict[str, Any] | None:
        directory = self.root / "runs" / inputs.input_key
        records = [
            record
            for path in directory.glob("*.json")
            if (record := self.load_run(path))["model_run"]["response_status"]
            == "completed"
            and not record["model_run"]["response_issues"]
            and record["mechanical_check"] is not None
        ]
        return (
            max(records, key=lambda item: _timezone_datetime(item["recorded_at_utc"]))
            if records
            else None
        )

    def save_review(self, reviewed: ReviewedClaim) -> Path:
        event = {
            "store_version": STORE_VERSION,
            "event_type": "review",
            "reviewed": asdict(reviewed),
        }
        path = self.root / "events" / f"{_digest(event)}.json"
        if path.exists():
            _read_content_addressed(path)
            return path
        _replay_events([*self._events(), event])
        return _write_once(path, event)

    def save_link(self, link: AccountLink) -> Path:
        event = {
            "store_version": STORE_VERSION,
            "event_type": "account_link",
            "link": asdict(link),
        }
        path = self.root / "events" / f"{_digest(event)}.json"
        if path.exists():
            _read_content_addressed(path)
            return path
        _replay_events([*self._events(), event])
        return _write_once(path, event)

    def _events(self) -> list[dict[str, Any]]:
        return [
            _read_content_addressed(path)
            for path in (self.root / "events").glob("*.json")
        ]

    def load_ledger(self) -> ClaimLedger:
        return _replay_events(self._events())


def _replay_events(events: list[dict[str, Any]]) -> ClaimLedger:
    ledger = ClaimLedger()
    for event in sorted(events, key=_event_order):
        if event.get("event_type") == "review":
            ledger.add_review(_reviewed_from_record(event["reviewed"]))
        elif event.get("event_type") == "account_link":
            ledger.add_link(AccountLink(**event["link"]))
        else:
            raise ValueError("Unsupported event type")
    return ledger


def _event_order(event: dict[str, Any]) -> tuple[datetime, int, str]:
    kind = event.get("event_type")
    if kind == "review":
        time = event["reviewed"]["decision"]["reviewed_at"]
        priority = 0
    elif kind == "account_link":
        time = event["link"]["reviewed_at"]
        priority = 1
    else:
        raise ValueError("Unsupported event type")
    return _timezone_datetime(time), priority, _digest(event)


def _reviewed_from_record(value: dict[str, Any]) -> ReviewedClaim:
    assertion_value = value["assertion"]
    provenance_value = assertion_value["provenance"]
    evidence = AnchoredSpan(**provenance_value["evidence"])
    attribution_value = provenance_value["attribution"]
    provenance = ClaimProvenance(
        **{
            **provenance_value,
            "evidence": evidence,
            "attribution": AnchoredSpan(**attribution_value)
            if attribution_value is not None
            else None,
        }
    )
    assertion = ClaimAssertion(
        **{
            **assertion_value,
            "subject_mention": AnchoredSpan(**assertion_value["subject_mention"]),
            "object_mention": AnchoredSpan(**assertion_value["object_mention"]),
            "provenance": provenance,
        }
    )
    decision_value = value["decision"]
    checks = decision_value["checks"]
    decision = ReviewDecision(
        **{
            **decision_value,
            "checks": SemanticChecks(**checks) if checks is not None else None,
        }
    )
    return ReviewedClaim(assertion, decision)
