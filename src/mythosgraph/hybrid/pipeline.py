"""Question-to-response API with injected graph, vector and answering clients."""

import hashlib

from mythosgraph.hybrid.answer_generation import generate_answer
from mythosgraph.hybrid.context_fusion import fuse_context
from mythosgraph.hybrid.graph_retrieval import plan_graph_question, retrieve_graph
from mythosgraph.hybrid.response import build_response
from mythosgraph.hybrid.vector_retrieval import retrieve_vector


def retrieve_hybrid_context(
    question,
    registry,
    vector_retriever,
    graph_driver=None,
    *,
    database="neo4j",
    depth=3,
    limit=25,
    top_k=20,
    max_chars=12000,
    max_items=12,
):
    plan = plan_graph_question(question, registry, depth=depth, limit=limit)
    if graph_driver is None and plan.status == "ready":
        graph = {
            "question": question,
            "plan": plan.to_record(),
            "status": "graph_unavailable",
            "evidence": [],
            "vector_required": True,
        }
    else:
        graph = retrieve_graph(
            question,
            registry,
            graph_driver,
            database=database,
            depth=depth,
            limit=limit,
        )
    vector = retrieve_vector(question, vector_retriever, graph, top_k=top_k)
    fused = fuse_context(
        question, graph, vector, max_chars=max_chars, max_items=max_items
    )
    return fused


def answer_hybrid(
    question,
    registry,
    vector_retriever,
    llm=None,
    graph_driver=None,
    *,
    database="neo4j",
    depth=3,
    limit=25,
    top_k=20,
    max_chars=12000,
    max_items=12,
):
    fused = retrieve_hybrid_context(
        question,
        registry,
        vector_retriever,
        graph_driver,
        database=database,
        depth=depth,
        limit=limit,
        top_k=top_k,
        max_chars=max_chars,
        max_items=max_items,
    )
    return build_response(question, fused, generate_answer(question, fused, llm))


def explore_hybrid(
    question,
    registry,
    vector_retriever,
    graph_driver=None,
    *,
    database="neo4j",
    top_k=12,
):
    """Expose checked retrieval evidence without calling an answer model."""
    fused = retrieve_hybrid_context(
        question,
        registry,
        vector_retriever,
        graph_driver,
        database=database,
        top_k=top_k,
    )
    generated = {
        "question": question,
        "status": "insufficient_evidence",
        "valid": True,
        "insufficient_evidence": True,
        "statements": [],
        "limitations": ["Evidence preview only; no answer was generated."],
        "context_sha256": hashlib.sha256(
            fused["rendered_context"].encode("utf-8")
        ).hexdigest(),
        "model": None,
        "semantic_review_required": True,
    }
    return build_response(question, fused, generated)
