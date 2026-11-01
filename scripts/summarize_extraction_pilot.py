"""Reconcile Task 5.5 model outputs with the prewritten labels and manual review.

    PYTHONPATH=src python scripts/summarize_extraction_pilot.py \
      --corpus-root /path/to/mythosgraph
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path
from typing import Any

from mythosgraph.ingestion.validation import CANONICAL_OUTPUT_FILES, load_passage_output

ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = ROOT / "data/eval/extraction_pilot_v1.json"
REVIEW_PATH = ROOT / "data/eval/extraction_pilot_review_v1.json"
RESULTS_PATH = ROOT / "data/processed/extraction_pilot_v1"


def summarize(corpus_root: Path) -> dict[str, Any]:
    pilot = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
    review = json.loads(REVIEW_PATH.read_text(encoding="utf-8"))
    if [p["passage_id"] for p in pilot["passages"]] != [
        p["passage_id"] for p in review["passages"]
    ]:
        raise ValueError("Pilot and review passage order differs")

    sources = {p["passage_id"].split(":", 1)[0] for p in pilot["passages"]}
    passages = {
        p["passage_id"]: p
        for source in sources
        for p in load_passage_output(corpus_root / CANONICAL_OUTPUT_FILES[source])
    }
    totals = {
        "passages": 0,
        "gold_claims": 0,
        "model_claims": 0,
        "semantic_matches": 0,
        "unsupported_claims": 0,
        "missed_claims": 0,
        "attribution_errors": 0,
        "schema_issues": 0,
        "span_issues": 0,
        "exact_spans": 0,
        "total_spans": 0,
        "fully_exact_claims": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "estimated_cost_usd": 0.0,
        "total_latency_ms": 0,
    }
    latencies = []
    for item, verdict in zip(pilot["passages"], review["passages"], strict=True):
        pid = item["passage_id"]
        path = RESULTS_PATH / f"{pid.replace(':', '__')}.json"
        result = json.loads(path.read_text(encoding="utf-8"))
        if result["passage_text_sha256"] != item["passage_text_sha256"]:
            raise ValueError(f"Result input hash differs from pilot: {pid}")
        if result["model_requested"] != review["model"]:
            raise ValueError(f"Result model differs from review: {pid}")
        claims = result["candidate"]["claims"]
        matched = {int(k): v for k, v in verdict["matched_candidate_to_gold"].items()}
        unsupported = {int(k) for k in verdict["unsupported_candidates"]}
        missed = set(verdict["missed_gold_indices"])
        if set(matched) | unsupported != set(range(len(claims))):
            raise ValueError(f"Review does not cover all model claims: {pid}")
        if set(matched.values()) | missed != set(range(len(item["expected_claims"]))):
            raise ValueError(f"Review does not cover all gold claims: {pid}")

        totals["passages"] += 1
        totals["gold_claims"] += len(item["expected_claims"])
        totals["model_claims"] += len(claims)
        totals["semantic_matches"] += len(matched)
        totals["unsupported_claims"] += len(unsupported)
        totals["missed_claims"] += len(missed)
        totals["attribution_errors"] += len(verdict["attribution_errors"])
        totals["schema_issues"] += sum(
            issue.startswith("schema:") for issue in result["mechanical_issues"]
        )
        totals["span_issues"] += sum(
            "text mismatch" in issue or "invalid offsets" in issue
            for issue in result["mechanical_issues"]
        )
        totals["input_tokens"] += result["input_tokens"]
        totals["output_tokens"] += result["output_tokens"]
        totals["estimated_cost_usd"] += result["estimated_cost_usd"]
        totals["total_latency_ms"] += result["latency_ms"]
        latencies.append(result["latency_ms"])

        text = passages[pid]["text"]
        for claim in claims:
            exact = []
            for field in ("subject", "object", "evidence", "attribution"):
                if field not in claim:
                    continue
                span = claim[field]
                valid = (
                    0 <= span["start"] < span["end"] <= len(text)
                    and text[span["start"] : span["end"]] == span["text"]
                )
                totals["total_spans"] += 1
                totals["exact_spans"] += valid
                exact.append(valid)
            totals["fully_exact_claims"] += all(exact)

    totals["semantic_precision"] = round(
        totals["semantic_matches"] / totals["model_claims"], 3
    )
    totals["semantic_recall"] = round(
        totals["semantic_matches"] / totals["gold_claims"], 3
    )
    totals["median_latency_ms"] = statistics.median(latencies)
    totals["estimated_cost_usd"] = round(totals["estimated_cost_usd"], 8)
    return totals


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(summarize(args.corpus_root), indent=2))


if __name__ == "__main__":
    main()
