from __future__ import annotations

import json
import math
import random
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import mean
from typing import Any

from mythosgraph.processing.chunking import ChunkRecord

QUERY_SET_PATH = "data/eval/retrieval_queries.json"
QUERY_SET_VERSION = "1.0"
CUTOFFS = (1, 5, 10)


def load_query_set(file_path: Path) -> dict[str, Any]:
    """Load the hand-labelled queries and check their structure."""
    query_set = json.loads(file_path.read_text(encoding="utf-8"))

    if query_set.get("query_set_version") != QUERY_SET_VERSION:
        raise ValueError(f"Query set version must be {QUERY_SET_VERSION}")

    label_sources = set(query_set["label_sources"])
    query_ids: set[str] = set()

    for query in query_set["queries"]:
        if query["query_id"] in query_ids:
            raise ValueError(f"Duplicate query_id: {query['query_id']}")
        query_ids.add(query["query_id"])

        if not query["query"].strip() or not query["relevant_passage_ids"]:
            raise ValueError(f"Query needs text and labels: {query['query_id']}")

        for passage_id in query["relevant_passage_ids"]:
            if passage_id.split(":", 1)[0] not in label_sources:
                raise ValueError(f"Label outside label_sources: {passage_id}")
            if ":note:" in passage_id:
                raise ValueError(f"Labels must be body passages: {passage_id}")

    return query_set


def check_labels_exist(
    query_set: Mapping[str, Any], chunks: Sequence[ChunkRecord]
) -> None:
    """Every labelled passage must be covered by at least one chunk."""
    covered = {passage_id for chunk in chunks for passage_id in chunk["passage_ids"]}
    missing = sorted(
        passage_id
        for query in query_set["queries"]
        for passage_id in query["relevant_passage_ids"]
        if passage_id not in covered
    )

    if missing:
        raise ValueError(f"Labelled passages missing from the chunks: {missing}")


def matched_labels(
    chunk: ChunkRecord, relevant: set[str], include_notes: bool
) -> set[str]:
    """Labelled passages that this chunk counts as evidence for.

    Strict matching needs the labelled body passage itself. With
    ``include_notes`` a note attached to a labelled passage also counts.
    """
    matches: set[str] = set()

    for passage_id in chunk["passage_ids"]:
        if passage_id in relevant:
            matches.add(passage_id)
        elif include_notes and ":note:" in passage_id:
            parent = passage_id.split(":note:", 1)[0]
            if parent in relevant:
                matches.add(parent)

    return matches


def query_metrics(
    ranked_chunks: Sequence[ChunkRecord],
    relevant_passage_ids: Sequence[str],
    include_notes: bool = False,
) -> dict[str, Any]:
    """Rank metrics for one query; a chunk is relevant if it matches a label."""
    relevant = set(relevant_passage_ids)
    gains = [
        1 if matched_labels(chunk, relevant, include_notes) else 0
        for chunk in ranked_chunks[: max(CUTOFFS)]
    ]
    first_rank = next((rank for rank, gain in enumerate(gains, 1) if gain), None)
    covered: set[str] = set()

    for chunk in ranked_chunks[: max(CUTOFFS)]:
        covered |= matched_labels(chunk, relevant, include_notes)

    relevant_chunks = sum(
        1 for chunk in ranked_chunks if matched_labels(chunk, relevant, include_notes)
    )
    ideal = [1] * min(relevant_chunks, max(CUTOFFS))
    dcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, 1))
    idcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(ideal, 1))
    metrics: dict[str, Any] = {
        f"hit@{cutoff}": int(first_rank is not None and first_rank <= cutoff)
        for cutoff in CUTOFFS
    }
    metrics["first_relevant_rank"] = first_rank
    metrics["mrr@10"] = 1 / first_rank if first_rank else 0.0
    metrics["label_recall@10"] = len(covered) / len(relevant)
    metrics["ndcg@10"] = dcg / idcg if idcg else 0.0
    return metrics


def aggregate_metrics(per_query: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    keys = [key for key in per_query[0] if key != "first_relevant_rank"]
    return {key: round(mean(query[key] for query in per_query), 4) for key in keys}


def evaluate_rankings(
    query_set: Mapping[str, Any],
    rankings: Mapping[str, Sequence[ChunkRecord]],
) -> dict[str, Any]:
    """Score ranked chunks per query, strict and with attached notes."""
    report: dict[str, Any] = {}

    for mode, include_notes in (("strict", False), ("with_notes", True)):
        per_query = {
            query["query_id"]: query_metrics(
                rankings[query["query_id"]],
                query["relevant_passage_ids"],
                include_notes,
            )
            for query in query_set["queries"]
        }
        report[mode] = {
            "aggregate": aggregate_metrics(list(per_query.values())),
            "per_query": per_query,
        }

    return report


def paired_bootstrap(
    per_query_a: Mapping[str, Mapping[str, Any]],
    per_query_b: Mapping[str, Mapping[str, Any]],
    metric: str = "mrr@10",
    samples: int = 10_000,
    seed: int = 0,
) -> dict[str, float]:
    """Mean difference a - b over the same queries, with a 95% bootstrap CI."""
    query_ids = sorted(per_query_a)

    if query_ids != sorted(per_query_b):
        raise ValueError("Paired bootstrap needs the same queries on both sides")

    differences = [
        per_query_a[query_id][metric] - per_query_b[query_id][metric]
        for query_id in query_ids
    ]
    rng = random.Random(seed)
    means = sorted(
        mean(rng.choices(differences, k=len(differences))) for _ in range(samples)
    )
    return {
        "metric": metric,
        "mean_difference": round(mean(differences), 4),
        "ci95_low": round(means[int(0.025 * samples)], 4),
        "ci95_high": round(means[int(0.975 * samples) - 1], 4),
        "a_better": sum(difference > 0 for difference in differences),
        "b_better": sum(difference < 0 for difference in differences),
    }
