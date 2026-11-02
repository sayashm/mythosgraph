"""Reproducible, observational error triage for the frozen Phase 8 run."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from mythosgraph.evaluation.phase8_ground_truth import GROUND_TRUTH_PATH
from mythosgraph.evaluation.phase8_metrics import METHODS, RELATION_GOLD_PATH, score_run
from mythosgraph.evaluation.phase8_questions import load_question_set
from mythosgraph.ingestion.validation import audit_ingestion_outputs

ANALYSIS_VERSION = "1.0"


def _selected_passages(response: dict) -> set[str]:
    passages = set()
    for source in response["Sources"]:
        if source["kind"] == "graph":
            passages.add(source["data"]["passage"]["passage_id"])
        else:
            passages.update(
                passage["passage_id"]
                for origin in source["data"]["origins"]
                for passage in origin["citation"]["passages"]
            )
    return passages


def triage_bucket(
    method: str,
    answerability: str,
    verdict: str,
    status: str,
    *,
    exact_gold_rank: int | None,
    exact_gold_selected: bool | None,
) -> str:
    """Partition observed failures for review; buckets are not causal labels."""
    if verdict == "correct":
        return "correct"
    if method == "graph":
        return "graph_not_ready"
    if status == "invalid_output":
        return "model_output_invalid"
    if answerability == "unanswerable":
        return "abstention_failure"
    if exact_gold_rank is None:
        return "exact_gold_not_retrieved"
    if not exact_gold_selected:
        return "exact_gold_not_selected"
    return "answer_synthesis_failure"


def analyze_run(root: Path, run_dir: Path) -> dict:
    scored = score_run(root, run_dir)
    metrics = {
        (row["question_id"], row["method"]): row for row in scored["per_question"]
    }
    questions, _ = load_question_set(root)
    gold = {
        item["question_id"]: item
        for item in json.loads((root / GROUND_TRUTH_PATH).read_text(encoding="utf-8"))[
            "labels"
        ]
    }
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    for item in questions["questions"]:
        qid = item["question_id"]
        label = gold[qid]
        expected = {evidence["passage_id"] for evidence in label["evidence"]}
        record = json.loads((run_dir / f"{qid}.json").read_text(encoding="utf-8"))
        for method in METHODS:
            result = record["results"][method]
            response = result["response"]
            metric = metrics[(qid, method)]
            if response["Answer"]["status"] != metric["answer_status"]:
                raise ValueError(f"Stale score row: {qid}/{method}")
            candidates = result["candidate_evidence"]["vector"]
            ranks = [
                hit["rank"] for hit in candidates if expected & set(hit["passage_ids"])
            ]
            rank = min(ranks) if ranks else None
            selected = (
                bool(expected & _selected_passages(response)) if expected else None
            )
            graph = result["candidate_evidence"]["graph"]
            plan = graph["plan"] if graph else None
            errors = response["Generation"].get("validation_errors", [])
            flags = []
            if (
                method != "vector"
                and manifest["graph_snapshot"]["node_counts"]["Claim"] == 0
            ):
                flags.append("graph_has_no_approved_claims")
            if plan is not None:
                if plan["status"] == "no_entity":
                    flags.append("graph_no_curated_entity_match")
                elif plan["reason"] == "unsupported_question_shape":
                    flags.append("graph_unsupported_question_shape")
                elif plan["reason"] == "narrative_vector_route":
                    flags.append("graph_narrative_vector_route")
            if metric["answerability"] == "answerable" and method != "graph":
                if rank is None:
                    flags.append("exact_gold_absent_top20")
                elif not selected:
                    flags.append("exact_gold_present_but_not_selected")
            if response["Answer"]["status"] == "invalid_output":
                flags.append("generation_invalid_output")
            if "Incomplete context requires insufficient evidence" in errors:
                flags.append("generation_incomplete_context_rule")
            if any("evidence label" in error.lower() for error in errors):
                flags.append("generation_evidence_label_error")
            if any("quote" in error.lower() for error in errors):
                flags.append("generation_support_quote_error")
            if metric["answerability"] == "unanswerable" and metric["statement_count"]:
                flags.append("unanswerable_nonempty_statement")
            if metric["statement_count"] > metric["supported_statement_count"]:
                flags.append("cited_statement_not_semantically_supported")
            if (
                metric["answerability"] == "answerable"
                and metric["answer_verdict"] != "correct"
            ):
                flags.append("answerable_not_fully_correct")
            rows.append(
                {
                    "question_id": qid,
                    "category": item["category"],
                    "method": method,
                    "answerability": metric["answerability"],
                    "answer_status": metric["answer_status"],
                    "answer_verdict": metric["answer_verdict"],
                    "triage_bucket": triage_bucket(
                        method,
                        metric["answerability"],
                        metric["answer_verdict"],
                        metric["answer_status"],
                        exact_gold_rank=rank,
                        exact_gold_selected=selected,
                    ),
                    "diagnostic_flags": flags,
                    "exact_gold_first_rank": rank,
                    "exact_gold_selected": selected,
                    "graph_plan_status": plan["status"] if plan else None,
                    "graph_plan_reason": plan["reason"] if plan else None,
                    "validation_errors": errors,
                    "context_incomplete": response["Retrieval"]["incomplete"],
                    "omitted_context_items": len(response["Retrieval"]["omitted"]),
                    "statement_count": metric["statement_count"],
                    "unsupported_statement_count": metric["statement_count"]
                    - metric["supported_statement_count"],
                }
            )
    if len(rows) != len(questions["questions"]) * len(METHODS):
        raise ValueError("Error analysis omitted a baseline response")
    summary = {}
    for method in METHODS:
        group = [row for row in rows if row["method"] == method]
        summary[method] = {
            "triage_buckets": dict(
                sorted(Counter(row["triage_bucket"] for row in group).items())
            ),
            "diagnostic_flags": dict(
                sorted(
                    Counter(
                        flag for row in group for flag in row["diagnostic_flags"]
                    ).items()
                )
            ),
            "incomplete_contexts": sum(row["context_incomplete"] for row in group),
            "omitted_context_items": sum(row["omitted_context_items"] for row in group),
        }
    graph_rows = [row for row in rows if row["method"] == "graph"]
    invalid = [row for row in rows if row["answer_status"] == "invalid_output"]
    relation_gold = json.loads((root / RELATION_GOLD_PATH).read_text(encoding="utf-8"))
    subset_qids = {item["question_id"] for item in relation_gold["relations"]}
    source_audit = audit_ingestion_outputs(root)
    return {
        "analysis_version": ANALYSIS_VERSION,
        "run_sha256": scored["run_sha256"],
        "answer_review_sha256": scored["answer_review_sha256"],
        "relation_gold_sha256": scored["relation_subset"]["gold_sha256"],
        "graph_snapshot": manifest["graph_snapshot"],
        "source_ingestion_audit": {
            key: source_audit[key]
            for key in ("source_count", "document_count", "passage_count")
        },
        "summary": summary,
        "graph_plan_statuses": dict(
            sorted(Counter(row["graph_plan_status"] for row in graph_rows).items())
        ),
        "graph_plan_reasons": dict(
            sorted(Counter(row["graph_plan_reason"] for row in graph_rows).items())
        ),
        "relation_subset_graph_plans": {
            row["question_id"]: {
                "status": row["graph_plan_status"],
                "reason": row["graph_plan_reason"],
            }
            for row in graph_rows
            if row["question_id"] in subset_qids
        },
        "model_invalid_json_count": sum(
            "Model returned invalid JSON" in row["validation_errors"] for row in invalid
        ),
        "source_parsing_causality": "not_identifiable_from_answer_run",
        "per_response": rows,
    }
