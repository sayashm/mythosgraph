"""Paired Phase 8 retrieval ablations with one shared answer generator."""

from __future__ import annotations

import time
from typing import Any

from mythosgraph.hybrid.answer_generation import generate_answer
from mythosgraph.hybrid.context_fusion import FUSION_VERSION, fuse_context
from mythosgraph.hybrid.graph_retrieval import retrieve_graph
from mythosgraph.hybrid.response import build_response
from mythosgraph.hybrid.vector_retrieval import retrieve_vector

METHODS = ("vector", "graph", "hybrid")


class _CachedRetriever:
    def __init__(self, result: dict[str, Any]):
        self.result = result

    def retrieve(self, question: str, *, top_k: int, source_ids=None):
        if self.result.get("top_k") != top_k or source_ids is not None:
            raise ValueError("Cached vector retrieval has different settings")
        return self.result


def run_question(
    question: str,
    registry,
    vector_retriever,
    graph_driver,
    llm,
    *,
    database: str = "neo4j",
    depth: int = 3,
    graph_limit: int = 25,
    top_k: int = 20,
    max_chars: int = 12000,
    max_items: int = 12,
) -> dict[str, Any]:
    """Retrieve once per channel, then answer all three controlled conditions."""
    if graph_driver is None:
        raise ValueError("Graph baseline requires a connected Neo4j driver")
    start = time.perf_counter()
    graph = retrieve_graph(
        question,
        registry,
        graph_driver,
        database=database,
        depth=depth,
        limit=graph_limit,
    )
    graph_seconds = time.perf_counter() - start
    if graph["status"] == "graph_unavailable":
        raise RuntimeError("Graph retrieval failed; cannot compare baselines")

    start = time.perf_counter()
    vector = retrieve_vector(question, vector_retriever, top_k=top_k)
    vector_seconds = time.perf_counter() - start
    if vector["status"] in {"vector_unavailable", "invalid_evidence"}:
        raise RuntimeError("Vector retrieval failed; cannot compare baselines")

    hybrid_vector = retrieve_vector(
        question,
        _CachedRetriever(
            {
                k: v
                for k, v in vector.items()
                if k not in ("question", "route", "reason")
            }
        ),
        graph,
        top_k=top_k,
    )
    conditions = {
        "vector": (None, vector, vector_seconds),
        "graph": (graph, None, graph_seconds),
        "hybrid": (
            graph,
            hybrid_vector,
            graph_seconds
            + (0.0 if hybrid_vector["status"] == "skipped" else vector_seconds),
        ),
    }
    results = {}
    for method in METHODS:
        graph_input, vector_input, retrieval_seconds = conditions[method]
        start = time.perf_counter()
        fused = fuse_context(
            question,
            graph_input,
            vector_input,
            max_chars=max_chars,
            max_items=max_items,
        )
        fusion_seconds = time.perf_counter() - start
        start = time.perf_counter()
        generated = generate_answer(question, fused, llm)
        generation_seconds = time.perf_counter() - start
        start = time.perf_counter()
        response = build_response(question, fused, generated)
        assembly_seconds = time.perf_counter() - start
        results[method] = {
            "method": method,
            "response": response,
            "candidate_evidence": {
                "graph": graph_input,
                "vector": [
                    {
                        k: hit[k]
                        for k in (
                            "rank",
                            "score",
                            "chunk_id",
                            "source_id",
                            "passage_ids",
                            "text_sha256",
                        )
                    }
                    for hit in (vector_input or {}).get("results", [])
                ],
                "vector_status": vector_input["status"]
                if vector_input
                else "not_supplied",
            },
            "context": {
                "fusion_version": FUSION_VERSION,
                "chars": fused["char_count"],
                "evidence_ids": [unit["id"] for unit in fused["units"]],
            },
            "seconds": {
                "retrieval": retrieval_seconds,
                "fusion": fusion_seconds,
                "generation": generation_seconds,
                "assembly": assembly_seconds,
                "total": retrieval_seconds
                + fusion_seconds
                + generation_seconds
                + assembly_seconds,
            },
        }
    return results
