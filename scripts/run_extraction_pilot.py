"""Run the fixed Task 5.5 ten-passage pilot with resumable local results.

Use an audited corpus root containing data/processed and data/raw. Results go
under data/processed/extraction_pilot_v1, which Git ignores.

    PYTHONPATH=src uv run --no-project --with openai --with jsonschema \
      --with python-dotenv python scripts/run_extraction_pilot.py \
      --corpus-root /path/to/mythosgraph --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from jsonschema import Draft202012Validator
from openai import OpenAI

from mythosgraph.extraction.prompt import (
    PROMPT_VERSION,
    build_claim_extraction_messages,
)
from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
)

ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = ROOT / "data/eval/extraction_pilot_v1.json"
SCHEMA_PATH = ROOT / "schemas/claim_extraction.schema.json"
DEFAULT_OUTPUT = ROOT / "data/processed/extraction_pilot_v1"


def _sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def load_cases(corpus_root: Path) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Audit the corpus and bind each hand-labelled case to its exact passage."""
    audit_ingestion_outputs(corpus_root)
    pilot = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
    if pilot.get("pilot_version") != "1.0" or len(pilot.get("passages", [])) != 10:
        raise ValueError("Pilot manifest must be version 1.0 with ten passages")

    source_ids = {item["passage_id"].split(":", 1)[0] for item in pilot["passages"]}
    passages = {
        passage["passage_id"]: passage
        for source_id in source_ids
        for passage in load_passage_output(
            corpus_root / CANONICAL_OUTPUT_FILES[source_id]
        )
    }
    cases = []
    seen = set()
    for item in pilot["passages"]:
        passage_id = item["passage_id"]
        if passage_id in seen:
            raise ValueError(f"Duplicate pilot passage: {passage_id}")
        seen.add(passage_id)
        passage = passages[passage_id]
        if _sha256_text(passage["text"]) != item["passage_text_sha256"]:
            raise ValueError(f"Pilot passage text changed: {passage_id}")
        cases.append((item, passage))
    return cases


def check_spans(payload: dict[str, Any], passage: dict[str, Any]) -> list[str]:
    """Mechanical span round-trip checks; semantic review is separate."""
    issues = []
    if payload.get("passage_id") != passage["passage_id"]:
        issues.append("passage_id mismatch")
    if payload.get("passage_text_sha256") != _sha256_text(passage["text"]):
        issues.append("passage text hash mismatch")
    text = passage["text"]
    for index, claim in enumerate(payload.get("claims", [])):
        for name in ("subject", "object", "evidence", "attribution"):
            span = claim.get(name)
            if span is None:
                continue
            start, end = span.get("start"), span.get("end")
            if (
                not isinstance(start, int)
                or isinstance(start, bool)
                or not isinstance(end, int)
                or isinstance(end, bool)
                or not 0 <= start < end <= len(text)
            ):
                issues.append(f"claim {index} {name}: invalid offsets")
            elif text[start:end] != span.get("text"):
                issues.append(f"claim {index} {name}: text mismatch")
    return issues


def result_path(output_dir: Path, passage_id: str) -> Path:
    return output_dir / f"{passage_id.replace(':', '__')}.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--model", default="gpt-6-luna")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--max-output-tokens", type=int, default=4000)
    parser.add_argument("--input-usd-per-million", type=float, default=0.10)
    parser.add_argument("--output-usd-per-million", type=float, default=0.50)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.limit <= 10:
        parser.error("--limit must be between 1 and 10")

    cases = load_cases(args.corpus_root)
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    schema_sha256 = hashlib.sha256(SCHEMA_PATH.read_bytes()).hexdigest()

    if args.dry_run:
        for item, passage in cases[: args.limit]:
            messages = build_claim_extraction_messages(passage)
            print(
                item["passage_id"],
                len(messages[0]["content"]),
                len(messages[1]["content"]),
            )
        return

    load_dotenv(args.corpus_root / ".env")
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("OPENAI_API_KEY is missing from the environment and corpus .env")
    client = OpenAI()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for item, passage in cases[: args.limit]:
        path = result_path(args.output_dir, item["passage_id"])
        if path.exists() and not args.force:
            old = json.loads(path.read_text(encoding="utf-8"))
            if (
                old.get("model_requested") == args.model
                and old.get("prompt_version") == PROMPT_VERSION
                and old.get("passage_text_sha256") == item["passage_text_sha256"]
                and old.get("schema_sha256") == schema_sha256
            ):
                print("cached", item["passage_id"])
                continue
            raise ValueError(f"Existing result has different settings: {path}")

        messages = build_claim_extraction_messages(passage)
        started = time.perf_counter()
        response = client.responses.create(
            model=args.model,
            instructions=messages[0]["content"],
            input=messages[1]["content"],
            text={"format": {"type": "json_object"}},
            reasoning={"effort": "none"},
            max_output_tokens=args.max_output_tokens,
            store=False,
        )
        latency_ms = round((time.perf_counter() - started) * 1000)
        output_text = response.output_text or ""
        issues = []
        try:
            payload = json.loads(output_text)
            if not isinstance(payload, dict):
                raise ValueError("Model output is not an object")
            issues.extend(
                f"schema: {error.message}" for error in validator.iter_errors(payload)
            )
            if not issues:
                issues.extend(check_spans(payload, passage))
        except (json.JSONDecodeError, ValueError) as error:
            payload = None
            issues.append(f"invalid JSON: {error}")

        input_tokens = response.usage.input_tokens if response.usage else 0
        output_tokens = response.usage.output_tokens if response.usage else 0
        estimated_cost = (
            input_tokens * args.input_usd_per_million
            + output_tokens * args.output_usd_per_million
        ) / 1_000_000
        record = {
            "pilot_version": "1.0",
            "passage_id": item["passage_id"],
            "passage_text_sha256": item["passage_text_sha256"],
            "prompt_version": PROMPT_VERSION,
            "schema_sha256": schema_sha256,
            "model_requested": args.model,
            "model_returned": response.model,
            "response_id": response.id,
            "response_status": response.status,
            "run_at_utc": datetime.now(UTC).isoformat(),
            "latency_ms": latency_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_cost_usd": round(estimated_cost, 8),
            "input_usd_per_million": args.input_usd_per_million,
            "output_usd_per_million": args.output_usd_per_million,
            "raw_output": output_text,
            "candidate": payload,
            "mechanical_issues": issues,
        }
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        print(
            "saved",
            item["passage_id"],
            "claims",
            len(payload.get("claims", [])) if payload else 0,
            "issues",
            len(issues),
            "ms",
            latency_ms,
        )


if __name__ == "__main__":
    main()
