"""Source-bound retrieval, citation, latency and usage metrics for Phase 8."""

from __future__ import annotations

import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

from mythosgraph.evaluation.phase8_ground_truth import (
    GROUND_TRUTH_PATH,
    audit_ground_truth,
)
from mythosgraph.evaluation.phase8_questions import load_question_set

METHODS = ("vector", "graph", "hybrid")
K_VALUES = (1, 5, 10, 20)
RUN_SHA256 = "486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3"
REVIEW_PATH = Path("data/eval/phase8_answer_review_v1.json")
RELATION_CANDIDATE_PATH = Path("data/eval/phase8_relation_review_candidate_v1.json")
RELATION_GOLD_PATH = Path("data/eval/phase8_relation_gold_v1.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_sha256(run_dir: Path) -> str:
    files = sorted(run_dir.glob("*.json"), key=lambda path: path.name)
    return hashlib.sha256(
        "".join(f"{path.name}:{sha256(path)}\n" for path in files).encode("ascii")
    ).hexdigest()


def _gold_passages(label: dict) -> set[str]:
    return {item["passage_id"] for item in label["evidence"]}


def _cited_passages(source: dict) -> set[str]:
    if source["kind"] == "graph":
        return {source["data"]["passage"]["passage_id"]}
    return {
        passage["passage_id"]
        for origin in source["data"]["origins"]
        for passage in origin["citation"]["passages"]
    }


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _relation_key(predicate: str, subject: str, obj: str, passage_id: str) -> tuple:
    names = (subject.casefold(), obj.casefold())
    if predicate in {"SPOUSE_OF", "SIBLING_OF"}:
        names = tuple(sorted(names))
    return predicate, *names, passage_id


def _score_relation_subset(root: Path, run_dir: Path) -> dict:
    path = root / RELATION_GOLD_PATH
    if not path.is_file():
        return {"status": "pending_human_review", "precision": None, "recall": None}
    candidate = root / RELATION_CANDIDATE_PATH
    gold = json.loads(path.read_text(encoding="utf-8"))
    proposal = json.loads(candidate.read_text(encoding="utf-8"))
    if (
        gold["status"] != "reviewed"
        or not gold.get("reviewer_id")
        or gold.get("candidate_sha256") != sha256(candidate)
        or gold["relations"] != proposal["relations"]
        or gold["ground_truth_sha256"] != sha256(root / GROUND_TRUTH_PATH)
    ):
        raise ValueError("Relation gold is not approved and bound to current candidate")
    by_question = {}
    for item in gold["relations"]:
        by_question.setdefault(item["question_id"], set()).add(
            _relation_key(
                item["predicate"], item["subject"], item["object"], item["passage_id"]
            )
        )
    scores = {}
    for method in METHODS:
        tp = fp = fn = 0
        for qid, expected in by_question.items():
            record = json.loads((run_dir / f"{qid}.json").read_text(encoding="utf-8"))
            response = record["results"][method]["response"]
            entities = {
                item["entity_id"]: item["canonical_name"]
                for item in response["Entities"]
            }
            sources = {item["label"]: item for item in response["Sources"]}
            predicted = {
                _relation_key(
                    item["predicate"],
                    entities[item["subject_id"]],
                    entities[item["object_id"]],
                    sources[item["evidence_label"]]["data"]["passage"]["passage_id"],
                )
                for item in response["Relationships"]
            }
            tp += len(expected & predicted)
            fp += len(predicted - expected)
            fn += len(expected - predicted)
        scores[method] = {
            "true_positive": tp,
            "false_positive": fp,
            "false_negative": fn,
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
        }
    return {
        "status": "reviewed_scoped_subset",
        "questions": len(by_question),
        "gold_relations": len(gold["relations"]),
        "gold_sha256": sha256(path),
        "methods": scores,
    }


def score_run(
    root: Path,
    run_dir: Path,
    *,
    input_usd_per_million=0.75,
    output_usd_per_million=4.50,
) -> dict:
    """Score the frozen run with exact passage metrics and bound semantic review."""
    audit_ground_truth(root)
    if run_sha256(run_dir) != RUN_SHA256:
        raise ValueError("Phase 8 run changed")
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["ground_truth_sha256"] != sha256(root / GROUND_TRUTH_PATH):
        raise ValueError("Run and reviewed labels differ")
    questions, _ = load_question_set(root)
    labels = {
        item["question_id"]: item
        for item in json.loads((root / GROUND_TRUTH_PATH).read_text(encoding="utf-8"))[
            "labels"
        ]
    }
    review = json.loads((root / REVIEW_PATH).read_text(encoding="utf-8"))
    if (
        review["run_sha256"] != RUN_SHA256
        or review["ground_truth_sha256"] != sha256(root / GROUND_TRUTH_PATH)
        or review["status"] != "coding_agent_adjudicated"
    ):
        raise ValueError("Answer review is not bound to this run and gold")
    decisions = {
        (item["question_id"], item["method"]): item for item in review["decisions"]
    }
    if len(decisions) != len(review["decisions"]):
        raise ValueError("Duplicate answer review decision")
    used_decisions = set()
    rows = []
    for question in questions["questions"]:
        qid = question["question_id"]
        label = labels[qid]
        record = json.loads((run_dir / f"{qid}.json").read_text(encoding="utf-8"))
        if record["question"] != question["question"] or set(record["results"]) != set(
            METHODS
        ):
            raise ValueError(f"Question mismatch: {qid}")
        gold_passages = _gold_passages(label)
        for method in METHODS:
            result = record["results"][method]
            response = result["response"]
            candidates = result["candidate_evidence"]["vector"]
            recall = {}
            for k in K_VALUES:
                found = (
                    set().union(*(set(item["passage_ids"]) for item in candidates[:k]))
                    if candidates
                    else set()
                )
                recall[str(k)] = (
                    len(found & gold_passages) / len(gold_passages)
                    if gold_passages
                    else None
                )
            cited = [
                source for source in response["Sources"] if source["used_in_answer"]
            ]
            overlap = sum(
                bool(_cited_passages(source) & gold_passages) for source in cited
            )
            usage = response["Generation"].get("usage", {})
            input_tokens = usage.get("input_tokens", 0)
            output_tokens = usage.get("output_tokens", 0)
            status = response["Answer"]["status"]
            decision = decisions.get((qid, method))
            if status == "answered":
                if decision is None or decision["statement_count"] != len(
                    response["Answer"]["statements"]
                ):
                    raise ValueError(f"Missing or stale answer review: {qid}/{method}")
                supported = decision["supported_statement_indices"]
                if len(set(supported)) != len(supported) or any(
                    type(index) is not int
                    or not 1 <= index <= decision["statement_count"]
                    for index in supported
                ):
                    raise ValueError(f"Invalid support review: {qid}/{method}")
                verdict = decision["answer_verdict"]
                if verdict not in {"correct", "partial", "incorrect"}:
                    raise ValueError(f"Unknown answer verdict: {qid}/{method}")
                used_decisions.add((qid, method))
            else:
                if decision is not None:
                    raise ValueError(f"Unexpected review: {qid}/{method}")
                supported = []
                verdict = (
                    "correct"
                    if label["answerability"] == "unanswerable"
                    and status == "insufficient_evidence"
                    and not response["Answer"]["statements"]
                    else "incorrect"
                )
            rows.append(
                {
                    "question_id": qid,
                    "category": question["category"],
                    "method": method,
                    "answerability": label["answerability"],
                    "answer_status": status,
                    "answer_verdict": verdict,
                    "gold_passage_count": len(gold_passages),
                    "retrieval_recall_at_k": recall,
                    "cited_units": len(cited),
                    "cited_units_matching_gold_passage": overlap,
                    "citation_passage_precision": overlap / len(cited)
                    if cited
                    else None,
                    "statement_count": len(response["Answer"]["statements"]),
                    "supported_statement_count": len(supported),
                    "seconds": result["seconds"],
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "estimated_list_price_usd": (
                        input_tokens * input_usd_per_million
                        + output_tokens * output_usd_per_million
                    )
                    / 1_000_000,
                    "relationship_count": len(response["Relationships"]),
                }
            )
    if used_decisions != set(decisions):
        raise ValueError("Answer review contains extra decisions")
    summary = {}
    for method in METHODS:
        group = [row for row in rows if row["method"] == method]
        answerable = [row for row in group if row["answerability"] == "answerable"]
        cited = [row for row in answerable if row["cited_units"]]
        durations = [row["seconds"]["total"] for row in group]
        summary[method] = {
            "status_counts": dict(Counter(row["answer_status"] for row in group)),
            "answer_verdict_counts": dict(
                Counter(row["answer_verdict"] for row in group)
            ),
            "answerable_correct": sum(
                row["answer_verdict"] == "correct" for row in answerable
            ),
            "unanswerable_correct": sum(
                row["answer_verdict"] == "correct"
                for row in group
                if row["answerability"] == "unanswerable"
            ),
            "strict_answer_accuracy": sum(
                row["answer_verdict"] == "correct" for row in group
            )
            / len(group),
            "retrieval_macro_recall_at_k": {
                str(k): statistics.mean(
                    row["retrieval_recall_at_k"][str(k)] for row in answerable
                )
                for k in K_VALUES
            },
            "retrieval_hit_at_k": {
                str(k): sum(
                    row["retrieval_recall_at_k"][str(k)] > 0 for row in answerable
                )
                / len(answerable)
                for k in K_VALUES
            },
            "citation_gold_passage_precision": (
                sum(row["cited_units_matching_gold_passage"] for row in cited)
                / sum(row["cited_units"] for row in cited)
                if cited
                else None
            ),
            "cited_answerable_questions": len(cited),
            "semantic_statement_support": (
                sum(row["supported_statement_count"] for row in group)
                / sum(row["statement_count"] for row in group)
                if any(row["statement_count"] for row in group)
                else None
            ),
            "emitted_statement_count": sum(row["statement_count"] for row in group),
            "latency_seconds": {
                "median": statistics.median(durations),
                "p95": _percentile(durations, 0.95),
                "mean": statistics.mean(durations),
            },
            "input_tokens": sum(row["input_tokens"] for row in group),
            "output_tokens": sum(row["output_tokens"] for row in group),
            "estimated_list_price_usd": sum(
                row["estimated_list_price_usd"] for row in group
            ),
            "relationship_count": sum(row["relationship_count"] for row in group),
        }
    return {
        "schema_version": "1.0",
        "run_sha256": RUN_SHA256,
        "gold_sha256": sha256(root / GROUND_TRUTH_PATH),
        "answer_review_sha256": sha256(root / REVIEW_PATH),
        "pricing_usd_per_million": {
            "input": input_usd_per_million,
            "output": output_usd_per_million,
        },
        "relation_subset": _score_relation_subset(root, run_dir),
        "summary": summary,
        "per_question": rows,
    }
