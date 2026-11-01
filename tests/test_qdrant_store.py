import dataclasses
from pathlib import Path

import pytest
from qdrant_client import QdrantClient, models

from mythosgraph.embeddings.store import DEFAULT_CONFIG
from mythosgraph.retrieval.qdrant_store import (
    PAYLOAD_FIELDS,
    CollectionSpec,
    chunk_payload,
    collection_spec,
    ensure_collection,
    is_local,
    open_client,
    point_id,
)


@pytest.fixture
def client(tmp_path):
    client = open_client(tmp_path)
    yield client
    client.close()


def make_chunk(chunk_id: str) -> dict:
    chunk = {field: f"{field}-value" for field in PAYLOAD_FIELDS}
    chunk.update(chunk_id=chunk_id, text="not stored in Qdrant", passage_ids=["p:1"])
    return chunk


def test_collection_name_tracks_model_and_cache_key():
    spec = collection_spec()
    other = dataclasses.replace(DEFAULT_CONFIG, max_seq_length=512)

    assert spec.name == f"chunks__embeddinggemma-2__{DEFAULT_CONFIG.cache_key()}"
    assert spec.dimension == 768
    assert spec.distance == "Cosine"
    assert collection_spec(other).name != spec.name


def test_point_id_is_a_stable_uuid_per_chunk():
    first = point_id("source:1:chunk:section_aware:0")

    assert first == point_id("source:1:chunk:section_aware:0")
    assert first != point_id("source:1:chunk:section_aware:1")
    assert len(first) == 36


def test_payload_keeps_citation_fields_and_leaves_out_the_text():
    payload = chunk_payload(make_chunk("source:1:chunk"))

    assert set(payload) == {*PAYLOAD_FIELDS, "payload_schema_version"}
    assert "text" not in payload
    assert payload["passage_ids"] == ["p:1"]


def test_ensure_collection_creates_once_and_keeps_points(client):
    spec = CollectionSpec(name="test_chunks", dimension=3)
    settings = ensure_collection(client, spec)

    assert is_local(client)
    assert settings == {
        "dimension": 3,
        "distance": "Cosine",
        "hnsw_m": 16,
        "hnsw_ef_construct": 100,
        "points": 0,
    }

    chunk = make_chunk("source:1:chunk")
    client.upsert(
        spec.name,
        [
            models.PointStruct(
                id=point_id(chunk["chunk_id"]),
                vector=[0.0, 3.0, 4.0],
                payload=chunk_payload(chunk),
            )
        ],
    )
    assert ensure_collection(client, spec)["points"] == 1

    hit = client.query_points(spec.name, query=[0.0, 0.6, 0.8], limit=1).points[0]
    assert hit.payload["chunk_id"] == "source:1:chunk"
    assert hit.score == pytest.approx(1.0)

    assert ensure_collection(client, spec, recreate=True)["points"] == 0


def test_ensure_collection_rejects_a_mismatched_collection(client):
    ensure_collection(client, CollectionSpec(name="test_chunks", dimension=3))

    with pytest.raises(ValueError, match="recreate it"):
        ensure_collection(client, CollectionSpec(name="test_chunks", dimension=4))
    with pytest.raises(ValueError, match="recreate it"):
        ensure_collection(
            client, CollectionSpec(name="test_chunks", dimension=3, distance="Dot")
        )


def test_local_collection_survives_reopening(tmp_path: Path):
    spec = CollectionSpec(name="test_chunks", dimension=3)
    client = open_client(tmp_path)
    ensure_collection(client, spec)
    client.close()

    reopened = QdrantClient(path=str(tmp_path / "data/qdrant"))
    try:
        assert reopened.collection_exists(spec.name)
    finally:
        reopened.close()
