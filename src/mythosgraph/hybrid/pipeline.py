"""Question-to-response API with injected graph, vector and answering clients."""

from mythosgraph.hybrid.answer_generation import generate_answer
from mythosgraph.hybrid.context_fusion import fuse_context
from mythosgraph.hybrid.graph_retrieval import plan_graph_question, retrieve_graph
from mythosgraph.hybrid.response import build_response
from mythosgraph.hybrid.vector_retrieval import retrieve_vector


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
    generated = generate_answer(question, fused, llm)
    return build_response(question, fused, generated)
