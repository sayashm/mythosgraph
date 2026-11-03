"""Check paired retrieval channel isolation and failure handling."""

import pytest

from mythosgraph.evaluation import phase8_baselines


class EmptyRetriever:
    def __init__(self):
        self.calls = 0

    def retrieve(self, question, *, top_k, source_ids=None):
        self.calls += 1
        assert top_k == 20
        assert source_ids is None
        return {"status": "empty", "results": [], "top_k": top_k}


def test_three_conditions_share_retrieval_but_isolate_channels(monkeypatch):
    graph_calls = []

    def graph(question, registry, driver, **kwargs):
        graph_calls.append(question)
        return {
            "question": question,
            "status": "empty",
            "evidence": [],
            "vector_required": True,
        }

    monkeypatch.setattr(phase8_baselines, "retrieve_graph", graph)
    retriever = EmptyRetriever()
    results = phase8_baselines.run_question(
        "Who are the parents of Zeus?", {}, retriever, object(), None
    )
    assert graph_calls == ["Who are the parents of Zeus?"]
    assert retriever.calls == 1
    assert set(results) == set(phase8_baselines.METHODS)
    assert results["vector"]["candidate_evidence"]["graph"] is None
    assert results["graph"]["candidate_evidence"]["vector_status"] == "not_supplied"
    assert results["hybrid"]["candidate_evidence"]["graph"]["status"] == "empty"
    assert all(
        r["response"]["Answer"]["status"] == "insufficient_evidence"
        for r in results.values()
    )


def test_unavailable_graph_refuses_pairing(monkeypatch):
    monkeypatch.setattr(
        phase8_baselines,
        "retrieve_graph",
        lambda *args, **kwargs: {"status": "graph_unavailable"},
    )
    retriever = EmptyRetriever()
    with pytest.raises(RuntimeError, match="Graph retrieval failed"):
        phase8_baselines.run_question(
            "Who are the parents of Zeus?", {}, retriever, object(), None
        )
    assert retriever.calls == 0
