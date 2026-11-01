from pathlib import Path

import numpy as np
import pytest
from qdrant_client import models

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    query_encoder,
)
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    PAYLOAD_FIELDS,
    CollectionSpec,
    chunk_payload,
    collection_spec,
    ensure_collection,
    open_client,
    point_id,
)
from mythosgraph.retrieval.search import search_filter, semantic_search

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = CollectionSpec(name="test_chunks", dimension=3)
VECTORS = {
    "a:body": [1.0, 0.0, 0.0],
    "a:note": [0.9, 0.1, 0.0],
    "b:body": [0.0, 1.0, 0.0],
}


def make_chunk(chunk_id: str) -> dict:
    source_id, content_kind = chunk_id.split(":")
    chunk = {field: f"{field}-{chunk_id}" for field in PAYLOAD_FIELDS}
    chunk.update(
        chunk_id=chunk_id,
        source_id=source_id,
        content_kind=content_kind,
        passage_ids=[f"{source_id}:1"],
        references=[f"ref {chunk_id}"],
        pages=[],
        text=f"text of {chunk_id}",
    )
    return chunk


@pytest.fixture
def indexed(tmp_path):
    client = open_client(tmp_path)
    ensure_collection(client, SPEC)
    chunks = {chunk_id: make_chunk(chunk_id) for chunk_id in VECTORS}
    client.upsert(
        SPEC.name,
        [
            models.PointStruct(
                id=point_id(chunk_id),
                vector=vector,
                payload=chunk_payload(chunks[chunk_id]),
            )
            for chunk_id, vector in VECTORS.items()
        ],
    )
    yield client, chunks
    client.close()


def test_search_filter_combines_sources_and_kinds():
    assert search_filter() is None

    only_body = search_filter(content_kinds=["body"])
    assert [condition.key for condition in only_body.must] == ["content_kind"]

    both = search_filter(["a", "b"], ["body"])
    assert [condition.key for condition in both.must] == ["source_id", "content_kind"]
    assert both.must[0].match.any == ["a", "b"]


def test_search_ranks_by_cosine_and_resolves_corpus_text(indexed):
    client, chunks = indexed
    results = semantic_search(client, SPEC, chunks, np.array([1.0, 0.05, 0.0]))

    assert [result["chunk_id"] for result in results] == ["a:body", "a:note", "b:body"]
    assert [result["rank"] for result in results] == [1, 2, 3]
    assert results[0]["text"] == "text of a:body"
    assert results[0]["references"] == ["ref a:body"]
    assert results[0]["score"] == pytest.approx(1 / np.sqrt(1 + 0.05**2), rel=1e-5)


def test_search_applies_top_k_and_filters(indexed):
    client, chunks = indexed
    query = np.array([1.0, 0.05, 0.0])

    assert len(semantic_search(client, SPEC, chunks, query, top_k=1)) == 1
    body = semantic_search(client, SPEC, chunks, query, content_kinds=["body"])
    assert [result["chunk_id"] for result in body] == ["a:body", "b:body"]
    only_b = semantic_search(client, SPEC, chunks, query, source_ids=["b"])
    assert [result["chunk_id"] for result in only_b] == ["b:body"]


def test_search_rejects_hits_that_do_not_match_the_corpus(indexed):
    client, chunks = indexed
    changed = dict(chunks, **{"a:body": dict(chunks["a:body"], text_sha256="new")})

    with pytest.raises(ValueError, match="reindex"):
        semantic_search(client, SPEC, changed, np.array([1.0, 0.0, 0.0]))

    missing = {key: value for key, value in chunks.items() if key != "a:body"}
    with pytest.raises(ValueError, match="reindex"):
        semantic_search(client, SPEC, missing, np.array([1.0, 0.0, 0.0]))


def test_query_encoder_uses_the_query_prompt_and_unit_length():
    calls = {}

    class FakeModel:
        def encode(self, texts, **kwargs):
            calls.update(kwargs)
            return np.array([[3.0, 4.0]] * len(texts), dtype=np.float32)

    vectors = query_encoder(FakeModel(), DEFAULT_CONFIG)(["question"])

    assert calls["prompt_name"] == "query"
    assert calls["normalize_embeddings"] is False
    assert vectors.dtype == np.float32
    assert np.allclose(vectors, [[0.6, 0.8]])


def test_running_server_finds_each_chunk_by_its_own_vector():
    """Integration check against the Docker server; skipped when it is down."""
    client = open_client(PROJECT_ROOT, DEFAULT_QDRANT_URL)

    try:
        client.info()
    except Exception:
        client.close()
        pytest.skip("Qdrant server is not running")

    try:
        chunks, vectors, manifest = load_corpus_embeddings(PROJECT_ROOT)
        spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])
        chunks_by_id = {chunk["chunk_id"]: chunk for chunk in chunks}

        if not client.collection_exists(spec.name):
            pytest.skip("Server collection is not built")

        for row in (0, len(chunks) // 2, len(chunks) - 1):
            top = semantic_search(client, spec, chunks_by_id, vectors[row], top_k=1)
            assert top[0]["score"] == pytest.approx(1.0, abs=1e-5)
            # Compare text, not chunk_id: a duplicated text has two equal points.
            assert top[0]["text"] == chunks[row]["text"]
    finally:
        client.close()
