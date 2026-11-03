"""Run and summarize the frozen Task 8.6 quote-extraction comparison.

Run each provider separately: --provider local, --provider cloud, then --summarize.
Outputs are local, unreviewed, and never imported into the graph.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import statistics
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv
from phase8_extraction_manifest import ROOT, load_corpus, text_hash, verify_manifest

from mythosgraph.extraction.claim_validation import (
    load_claim_schema,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import (
    load_entity_registry,
    normalize_name,
)
from mythosgraph.extraction.quote_pipeline import (
    anchor_quote_payload,
    load_quote_schema,
    strict_quote_format,
)
from mythosgraph.extraction.quote_prompt import (
    QUOTE_PROMPT_VERSION,
    SYSTEM_PROMPT,
    build_quote_extraction_messages,
)

OUTPUT = ROOT / "data/benchmarks/phase8/extraction_100_v1"
LOCAL_MODEL = "mlx-community/Qwen3-1.7B-4bit"
LOCAL_REVISION = "3b1b1768f8f8cf8351c712464f906e86c2b8269e"
CLOUD_MODEL = "gpt-6-luna"
MAX_OUTPUT_TOKENS = 4000
INPUT_USD_PER_MILLION = 0.10
OUTPUT_USD_PER_MILLION = 0.50


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def messages_for(passage: dict, schema: dict) -> list[dict[str, str]]:
    messages = build_quote_extraction_messages(passage)
    messages[1]["content"] += "\nOutput JSON Schema:\n" + json.dumps(
        schema, separators=(",", ":")
    )
    return messages


def result_path(provider: str, passage_id: str) -> Path:
    return OUTPUT / provider / (passage_id.replace(":", "__") + ".json")


def local_generate(
    model, tokenizer, messages: list[dict[str, str]]
) -> tuple[str, int, int, str]:
    from mlx_lm import stream_generate
    from mlx_lm.sample_utils import make_sampler

    prompt = tokenizer.apply_chat_template(
        messages, add_generation_prompt=True, enable_thinking=False
    )
    last = None
    parts = []
    for item in stream_generate(
        model,
        tokenizer,
        prompt,
        max_tokens=MAX_OUTPUT_TOKENS,
        sampler=make_sampler(temp=0),
    ):
        parts.append(item.text)
        last = item
    return (
        "".join(parts),
        len(prompt),
        last.generation_tokens if last else 0,
        "completed" if last else "empty",
    )


def cloud_generate(
    client, messages: list[dict[str, str]], schema: dict
) -> tuple[str, int, int, str, str | None]:
    response = client.responses.create(
        model=CLOUD_MODEL,
        instructions=messages[0]["content"],
        input=messages[1]["content"],
        text={"format": strict_quote_format(schema)},
        reasoning={"effort": "none"},
        max_output_tokens=MAX_OUTPUT_TOKENS,
        store=False,
    )
    usage = response.usage
    return (
        response.output_text or "",
        usage.input_tokens if usage else 0,
        usage.output_tokens if usage else 0,
        response.status,
        response.model,
    )


def evaluate(
    raw: str, passage: dict, quote_schema: dict, candidate_schema: dict, registry
) -> dict:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        return {
            "json_valid": False,
            "schema_valid": False,
            "issues": [f"invalid_json: {error.msg}"],
            "proposals": 0,
            "anchored": 0,
            "review_required": 0,
            "blocked": 0,
            "claims": [],
        }
    anchored = anchor_quote_payload(payload, passage, quote_schema)
    if anchored.record_issues:
        return {
            "json_valid": True,
            "schema_valid": False,
            "issues": list(anchored.record_issues),
            "proposals": len(payload.get("claims", []))
            if isinstance(payload, dict) and isinstance(payload.get("claims"), list)
            else 0,
            "anchored": 0,
            "review_required": 0,
            "blocked": 0,
            "claims": [],
        }
    candidate = anchored.candidate_record
    checked = validate_candidate_record(candidate, passage, registry, candidate_schema)
    return {
        "json_valid": True,
        "schema_valid": True,
        "issues": [
            f"claim_{x.claim_index}:{x.field}:{x.reason}" for x in anchored.quote_issues
        ]
        + list(checked.record_issues),
        "proposals": len(payload["claims"]),
        "anchored": len(anchored.anchored_indices),
        "review_required": sum(c.status == "review_required" for c in checked.claims),
        "blocked": sum(c.status == "blocked" for c in checked.claims),
        "claims": [
            {
                "subject": c["subject"]["text"],
                "predicate": c["predicate"],
                "object": c["object"]["text"],
                "attribution": c.get("attribution", {}).get("text"),
            }
            for c in candidate["claims"]
        ],
    }


def run(provider: str, limit: int | None = None) -> None:
    manifest = verify_manifest()
    corpus = load_corpus()
    schema_path = ROOT / "schemas/claim_quotes_v2.schema.json"
    candidate_schema_path = ROOT / "schemas/claim_extraction.schema.json"
    registry_path = ROOT / "data/entity_registry.json"
    quote_schema = load_quote_schema(schema_path)
    candidate_schema = load_claim_schema(candidate_schema_path)
    registry = load_entity_registry(registry_path)
    manifest_hash = sha256_file(ROOT / "data/eval/phase8_extraction_100_v1.json")
    schema_hash = sha256_file(schema_path)
    candidate_schema_hash = sha256_file(candidate_schema_path)
    registry_hash = sha256_file(registry_path)
    prompt_hash = text_hash(SYSTEM_PROMPT)
    client = None
    model = tokenizer = None
    if provider == "cloud":
        load_dotenv(ROOT / ".env")
        if not os.getenv("OPENAI_API_KEY"):
            raise RuntimeError("OPENAI_API_KEY missing")
        from openai import OpenAI

        client = OpenAI()
    else:
        from mlx_lm import load

        model_path = (
            Path.home()
            / ".cache/huggingface/hub"
            / f"models--mlx-community--Qwen3-1.7B-4bit/snapshots/{LOCAL_REVISION}"
        )
        if not model_path.is_dir():
            raise FileNotFoundError(f"Pinned local model is not cached: {model_path}")
        model, tokenizer = load(str(model_path))
    for item in manifest["passages"][:limit]:
        passage = corpus[item["passage_id"]]
        path = result_path(provider, item["passage_id"])
        if path.exists():
            previous = json.loads(path.read_text())
            if (
                previous["manifest_sha256"],
                previous["schema_sha256"],
                previous["candidate_schema_sha256"],
                previous["entity_registry_sha256"],
                previous["prompt_sha256"],
                previous["passage_text_sha256"],
                previous["max_output_tokens"],
            ) != (
                manifest_hash,
                schema_hash,
                candidate_schema_hash,
                registry_hash,
                prompt_hash,
                item["passage_text_sha256"],
                MAX_OUTPUT_TOKENS,
            ):
                raise ValueError(f"Cached run settings differ: {path}")
            print("cached", provider, item["passage_id"], flush=True)
            continue
        messages = messages_for(passage, quote_schema)
        started = time.perf_counter()
        if provider == "cloud":
            raw, input_tokens, output_tokens, status, returned = cloud_generate(
                client, messages, quote_schema
            )
        else:
            raw, input_tokens, output_tokens, status = local_generate(
                model, tokenizer, messages
            )
            returned = LOCAL_MODEL
        latency_ms = round((time.perf_counter() - started) * 1000)
        scored = evaluate(raw, passage, quote_schema, candidate_schema, registry)
        record = {
            "version": "1.0",
            "provider": provider,
            "passage_id": item["passage_id"],
            "passage_text_sha256": item["passage_text_sha256"],
            "manifest_sha256": manifest_hash,
            "schema_sha256": schema_hash,
            "candidate_schema_sha256": candidate_schema_hash,
            "entity_registry_sha256": registry_hash,
            "prompt_sha256": prompt_hash,
            "prompt_version": QUOTE_PROMPT_VERSION,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "model_requested": CLOUD_MODEL if provider == "cloud" else LOCAL_MODEL,
            "model_revision": LOCAL_REVISION if provider == "local" else None,
            "model_returned": returned,
            "response_status": status,
            "recorded_at_utc": datetime.now(UTC).isoformat(),
            "latency_ms": latency_ms,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "estimated_api_cost_usd": round(
                (
                    input_tokens * INPUT_USD_PER_MILLION
                    + output_tokens * OUTPUT_USD_PER_MILLION
                )
                / 1_000_000,
                8,
            )
            if provider == "cloud"
            else None,
            "raw_output": raw,
            "evaluation": scored,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        print(
            "saved",
            provider,
            item["passage_id"],
            "proposals",
            scored["proposals"],
            "anchored",
            scored["anchored"],
            "ms",
            latency_ms,
            flush=True,
        )


def summarize() -> dict:
    manifest = verify_manifest()
    manifest_hash = sha256_file(ROOT / "data/eval/phase8_extraction_100_v1.json")
    schema_hash = sha256_file(ROOT / "schemas/claim_quotes_v2.schema.json")
    candidate_schema_hash = sha256_file(ROOT / "schemas/claim_extraction.schema.json")
    registry_hash = sha256_file(ROOT / "data/entity_registry.json")
    prompt_hash = text_hash(SYSTEM_PROMPT)
    pilot = json.loads((ROOT / "data/eval/extraction_pilot_v1.json").read_text())
    gold = {p["passage_id"]: p["expected_claims"] for p in pilot["passages"]}
    rows = {}
    for provider in ("local", "cloud"):
        records = [
            json.loads(result_path(provider, item["passage_id"]).read_text())
            for item in manifest["passages"]
        ]
        for item, record in zip(manifest["passages"], records):
            if (
                record["provider"] != provider
                or record["passage_id"] != item["passage_id"]
                or record["passage_text_sha256"] != item["passage_text_sha256"]
                or record["manifest_sha256"] != manifest_hash
                or record["schema_sha256"] != schema_hash
                or record["candidate_schema_sha256"] != candidate_schema_hash
                or record["entity_registry_sha256"] != registry_hash
                or record["prompt_sha256"] != prompt_hash
                or record["max_output_tokens"] != MAX_OUTPUT_TOKENS
            ):
                raise ValueError(
                    f"Mismatched run record: {provider} {item['passage_id']}"
                )
        evaluation = [r["evaluation"] for r in records]
        pilot_tp = pilot_fp = pilot_fn = 0
        for record in records:
            pid = record["passage_id"]
            if pid not in gold:
                continue
            predicted = {triple_key(c) for c in record["evaluation"]["claims"]}
            expected = {triple_key(c) for c in gold[pid]}
            pilot_tp += len(predicted & expected)
            pilot_fp += len(predicted - expected)
            pilot_fn += len(expected - predicted)
        rows[provider] = {
            "run_sha256": run_hash(provider, manifest),
            "passages": len(records),
            "json_valid": sum(e["json_valid"] for e in evaluation),
            "schema_valid": sum(e["schema_valid"] for e in evaluation),
            "proposals": sum(e["proposals"] for e in evaluation),
            "anchored": sum(e["anchored"] for e in evaluation),
            "review_required": sum(e["review_required"] for e in evaluation),
            "blocked": sum(e["blocked"] for e in evaluation),
            "empty_valid": sum(
                e["schema_valid"] and e["proposals"] == 0 for e in evaluation
            ),
            "latency_median_ms": round(
                statistics.median(r["latency_ms"] for r in records)
            ),
            "latency_total_ms": sum(r["latency_ms"] for r in records),
            "input_tokens": sum(r["input_tokens"] for r in records),
            "output_tokens": sum(r["output_tokens"] for r in records),
            "estimated_api_cost_usd": round(
                sum(r["estimated_api_cost_usd"] or 0 for r in records), 6
            ),
            "issue_counts": dict(
                Counter(
                    issue.split(":")[-1] for e in evaluation for issue in e["issues"]
                )
            ),
            "pilot_strict_triples": {
                "passages": len(gold),
                "matched": pilot_tp,
                "unmatched_output": pilot_fp,
                "missed_gold": pilot_fn,
                "precision": round(pilot_tp / (pilot_tp + pilot_fp), 4)
                if pilot_tp + pilot_fp
                else None,
                "recall": round(pilot_tp / (pilot_tp + pilot_fn), 4)
                if pilot_tp + pilot_fn
                else None,
            },
        }
    summary = {
        "version": "1.0",
        "manifest_sha256": manifest_hash,
        "quote_schema_sha256": schema_hash,
        "candidate_schema_sha256": candidate_schema_hash,
        "entity_registry_sha256": registry_hash,
        "model_local": LOCAL_MODEL,
        "model_local_revision": LOCAL_REVISION,
        "model_cloud": CLOUD_MODEL,
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "results": rows,
    }
    path = OUTPUT / "summary.json"
    path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    return summary


def run_hash(provider: str, manifest: dict) -> str:
    digest = hashlib.sha256()
    for item in manifest["passages"]:
        path = result_path(provider, item["passage_id"])
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def triple_key(claim: dict) -> tuple[str, str, str]:
    subject = normalize_name(claim["subject"])
    object_ = normalize_name(claim["object"])
    predicate = claim["predicate"]
    if predicate in {"SPOUSE_OF", "SIBLING_OF"}:
        subject, object_ = sorted((subject, object_))
    return predicate, subject, object_


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("local", "cloud"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--summarize", action="store_true")
    args = parser.parse_args()
    if args.summarize:
        print(json.dumps(summarize(), indent=2))
    elif args.provider:
        run(args.provider, args.limit)
    else:
        parser.error("Specify --provider or --summarize")


if __name__ == "__main__":
    main()
