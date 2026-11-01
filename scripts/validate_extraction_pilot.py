"""Audit Task 5.5 candidates without accepting or changing model output.

    uv run python scripts/validate_extraction_pilot.py \
      --corpus-root /path/to/mythosgraph
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Any

from mythosgraph.extraction.claim_validation import (
    load_claim_schema,
    propose_unique_span_repairs,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
)

ROOT = Path(__file__).resolve().parents[1]
PILOT_PATH = ROOT / "data/eval/extraction_pilot_v1.json"
REGISTRY_PATH = ROOT / "data/entity_registry.json"
SCHEMA_PATH = ROOT / "schemas/claim_extraction.schema.json"
DEFAULT_RESULTS = ROOT / "data/processed/extraction_pilot_v1"
DEFAULT_OUTPUT = ROOT / "data/processed/extraction_validation_report.json"


def audit_pilot(corpus_root: Path, results_dir: Path) -> dict[str, Any]:
    audit_ingestion_outputs(corpus_root)
    manifest = json.loads(PILOT_PATH.read_text(encoding="utf-8"))
    registry = load_entity_registry(REGISTRY_PATH)
    schema = load_claim_schema(SCHEMA_PATH)
    source_ids = {item["passage_id"].split(":", 1)[0] for item in manifest["passages"]}
    passages = {
        p["passage_id"]: p
        for source_id in source_ids
        for p in load_passage_output(corpus_root / CANONICAL_OUTPUT_FILES[source_id])
    }

    totals: Counter[str] = Counter()
    cases = []
    for item in manifest["passages"]:
        passage_id = item["passage_id"]
        passage = passages[passage_id]
        if (
            hashlib.sha256(passage["text"].encode("utf-8")).hexdigest()
            != item["passage_text_sha256"]
        ):
            raise ValueError(f"Pilot passage hash changed: {passage_id}")
        result_path = results_dir / f"{passage_id.replace(':', '__')}.json"
        model_result = json.loads(result_path.read_text(encoding="utf-8"))
        payload = model_result["candidate"]
        original = validate_candidate_record(payload, passage, registry, schema)
        raw_claims = payload.get("claims") if isinstance(payload, dict) else None
        raw_claim_count = len(raw_claims) if isinstance(raw_claims, list) else 0
        totals["records"] += 1
        totals["model_claims"] += raw_claim_count
        totals["original_blocked"] += sum(
            claim.status == "blocked" for claim in original.claims
        )
        totals["original_review_required"] += sum(
            claim.status == "review_required" for claim in original.claims
        )

        if original.record_issues:
            totals["record_failures"] += 1
            totals["original_blocked"] += raw_claim_count
            cases.append(
                {
                    "passage_id": passage_id,
                    "original": asdict(original),
                    "offset_suggestions": [],
                    "after_suggestions": [],
                }
            )
            continue

        proposals = []
        repairable_indices = []
        repairable_claims = []
        for index, claim in enumerate(payload["claims"]):
            proposal = propose_unique_span_repairs(claim, passage["text"])
            proposals.append(
                {
                    "index": index,
                    "changed_fields": proposal.changed_fields,
                    "unresolved_fields": proposal.unresolved_fields,
                    "proposed_candidate": proposal.candidate,
                }
            )
            if proposal.candidate is None:
                totals["ambiguous_or_absent_quote"] += 1
            else:
                totals["fully_anchorable_quote"] += 1
                repairable_indices.append(index)
                repairable_claims.append(proposal.candidate)

        repaired_payload = dict(payload)
        repaired_payload["claims"] = repairable_claims
        after_proposals = validate_candidate_record(
            repaired_payload, passage, registry, schema
        )
        proposed_checks = [
            {"original_index": index, **asdict(check)}
            for index, check in zip(
                repairable_indices, after_proposals.claims, strict=True
            )
        ]
        totals["proposed_blocked"] += sum(
            check.status == "blocked" for check in after_proposals.claims
        )
        totals["proposed_review_required"] += sum(
            check.status == "review_required" for check in after_proposals.claims
        )
        cases.append(
            {
                "passage_id": passage_id,
                "original": asdict(original),
                "offset_suggestions": proposals,
                "after_suggestions": proposed_checks,
            }
        )

    return {
        "validation_version": "1.0",
        "pilot_manifest_sha256": hashlib.sha256(PILOT_PATH.read_bytes()).hexdigest(),
        "entity_registry_sha256": hashlib.sha256(
            REGISTRY_PATH.read_bytes()
        ).hexdigest(),
        "claim_schema_sha256": hashlib.sha256(SCHEMA_PATH.read_bytes()).hexdigest(),
        "totals": dict(sorted(totals.items())),
        "cases": cases,
        "accepted_claims": 0,
        "acceptance_note": "Mechanical checks and quote suggestions never replace semantic and provenance review.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, default=ROOT)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = audit_pilot(args.corpus_root, args.results_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report["totals"], indent=2))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
