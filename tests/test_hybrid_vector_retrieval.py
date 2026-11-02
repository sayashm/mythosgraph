from types import SimpleNamespace

import numpy as np
import pytest
from qdrant_client import QdrantClient, models
from test_citations import PASSAGES, SOURCE, make_chunk

from mythosgraph.hybrid.vector_retrieval import VectorRetriever, retrieve_vector
from mythosgraph.retrieval.qdrant_store import (
    CollectionSpec,
    chunk_payload,
    ensure_collection,
    point_id,
)


@pytest.fixture
def retriever():
    client = QdrantClient(":memory:")
    spec = CollectionSpec("hybrid_test", 3)
    ensure_collection(client, spec)
    chunk = make_chunk([("lib:2.5.1", 0, len(PASSAGES["lib:2.5.1"]["text"]))])
    chunk.update(
        text=PASSAGES["lib:2.5.1"]["text"],
        passage_ids=["lib:2.5.1"],
        document_id="document:lib",
        language="en",
        sections=["2.5.1"],
        word_count=12,
    )
    client.upsert(
        spec.name,
        [
            models.PointStruct(
                id=point_id(chunk["chunk_id"]),
                vector=[1.0, 0.0, 0.0],
                payload=chunk_payload(chunk),
            )
        ],
    )
    result = VectorRetriever(
        client,
        spec,
        {chunk["chunk_id"]: chunk},
        lambda texts: np.array([[1.0, 0.0, 0.0]]),
        PASSAGES,
        {"lib": SOURCE},
    )
    yield result
    result.close()


def test_qdrant_hits_have_roundtrip_citations(retriever):
    result = retriever.retrieve("Describe Heracles labours.", top_k=1)
    assert result["status"] == "evidence"
    hit = result["results"][0]
    assert hit["citation"]["passages"][0]["quote"] == hit["text"]
    assert hit["score"] == pytest.approx(1.0)
    assert hit["content_kind"] == "body"


def test_stale_index_and_citation_are_rejected(retriever):
    chunk = next(iter(retriever.chunks_by_id.values()))
    chunk["text_sha256"] = "bad"
    assert retriever.retrieve("Describe Heracles.")["status"] == "invalid_evidence"


def test_source_filter_and_bounds(retriever):
    assert (
        retriever.retrieve("Tell me about Heracles.", source_ids=["lib"])["status"]
        == "evidence"
    )
    with pytest.raises(ValueError):
        retriever.retrieve("question", source_ids=["unknown"])
    with pytest.raises(ValueError):
        retriever.retrieve("question", top_k=True)


def test_complete_graph_skips_but_empty_graph_and_narrative_retrieve():
    calls = []
    fake = SimpleNamespace(
        retrieve=lambda *a, **k: (
            calls.append(a) or {"status": "evidence", "results": ["checked hit"]}
        )
    )
    graph = {
        "question": "Who are parents of Zeus?",
        "status": "evidence",
        "evidence": ["claim"],
        "vector_required": False,
        "truncated": False,
    }
    assert (
        retrieve_vector("Who are parents of Zeus?", fake, graph)["status"] == "skipped"
    )
    assert calls == []
    assert retrieve_vector("Describe Zeus.", fake, graph)["status"] == "evidence"
    assert (
        retrieve_vector(
            "Who are parents of Zeus?",
            fake,
            {"status": "empty", "vector_required": True},
        )["status"]
        == "evidence"
    )
    assert len(calls) == 2


def test_corrupt_citation_and_transport_failure(retriever, monkeypatch):
    from qdrant_client.http.exceptions import ResponseHandlingException

    chunk = next(iter(retriever.chunks_by_id.values()))
    chunk["spans"][0]["start"] += 1
    assert retriever.retrieve("Describe Heracles.")["status"] == "invalid_evidence"

    def fail(*args, **kwargs):
        raise ResponseHandlingException(RuntimeError("private detail"))

    monkeypatch.setattr(retriever.client, "query_points", fail)
    result = retriever.retrieve("Describe Heracles.")
    assert result["status"] == "vector_unavailable"
    assert "private detail" not in str(result)
