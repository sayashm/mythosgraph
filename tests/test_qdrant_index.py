import json
from pathlib import Path

import numpy as np
import pytest
from qdrant_client import models

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    EMBEDDING_MANIFEST_NAME,
    load_corpus_embeddings,
)
from mythosgraph.embeddings.store import corpus_path as embedding_corpus_path
from mythosgraph.retrieval.qdrant_index import (
    audit_index,
    check_index_manifest,
    index_chunks,
    index_manifest,
    index_manifest_path,
    write_index_manifest,
)
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    PAYLOAD_FIELDS,
    CollectionSpec,
    check_collection,
    collection_spec,
    ensure_collection,
    open_client,
    point_id,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SPEC = CollectionSpec(name="test_chunks", dimension=3)


def make_chunk(index: int) -> dict:
    chunk = {field: f"{field}-{index}" for field in PAYLOAD_FIELDS}
    chunk.update(chunk_id=f"source:{index}:chunk", passage_ids=[f"source:{index}"])
    return chunk


def make_vectors(count: int) -> np.ndarray:
    vectors = np.arange(1, 3 * count + 1, dtype=np.float32).reshape(count, 3)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


@pytest.fixture
def client(tmp_path):
    client = open_client(tmp_path)
    ensure_collection(client, SPEC)
    yield client
    client.close()


def test_indexing_twice_gives_one_point_per_chunk(client):
    chunks = [make_chunk(index) for index in range(5)]
    vectors = make_vectors(5)

    assert index_chunks(client, SPEC, chunks, vectors) == {"upserted": 5, "deleted": 0}
    assert index_chunks(client, SPEC, chunks, vectors) == {"upserted": 5, "deleted": 0}

    audit = audit_index(client, SPEC, chunks, vectors)
    assert audit["points"] == 5
    assert audit["unique_chunk_ids"] == 5
    assert audit["max_vector_error"] < 1e-6


def test_reindexing_removes_stale_points_and_updates_payloads(client):
    chunks = [make_chunk(index) for index in range(4)]
    index_chunks(client, SPEC, chunks, make_vectors(4))

    current = chunks[:2] + [dict(chunks[2], pages=[7])]
    vectors = make_vectors(4)[:3]

    assert index_chunks(client, SPEC, current, vectors)["deleted"] == 1
    audit_index(client, SPEC, current, vectors)
    point = client.retrieve(SPEC.name, [point_id(current[2]["chunk_id"])])[0]
    assert point.payload["pages"] == [7]


def test_audit_rejects_missing_extra_and_stale_points(client):
    chunks = [make_chunk(index) for index in range(3)]
    vectors = make_vectors(3)
    index_chunks(client, SPEC, chunks, vectors)

    with pytest.raises(ValueError, match="corpus has 4"):
        audit_index(client, SPEC, [*chunks, make_chunk(3)], make_vectors(4))

    changed = [chunks[0], chunks[1], dict(chunks[2], references=["moved"])]
    with pytest.raises(ValueError, match="Payload is stale"):
        audit_index(client, SPEC, changed, vectors)

    with pytest.raises(ValueError, match="Vector differs"):
        audit_index(client, SPEC, chunks, vectors[::-1].copy())

    client.upsert(
        SPEC.name,
        [models.PointStruct(id=point_id("other"), vector=[1, 0, 0], payload={})],
    )
    with pytest.raises(ValueError, match="corpus has 3"):
        audit_index(client, SPEC, chunks, vectors)


def test_index_rejects_duplicate_chunk_ids_and_wrong_shapes(client):
    with pytest.raises(ValueError, match="unique"):
        index_chunks(client, SPEC, [make_chunk(0), make_chunk(0)], make_vectors(2))
    with pytest.raises(ValueError, match="dimension 3"):
        index_chunks(client, SPEC, [make_chunk(0)], np.ones((1, 4), np.float32))


def test_index_manifest_must_match_current_embeddings(tmp_path, client):
    chunks = [make_chunk(0)]
    vectors = make_vectors(1)
    index_chunks(client, SPEC, chunks, vectors)
    embedding_manifest = {
        "cache_key": "key",
        "vectors_sha256": "abc",
        "chunk_manifest_sha256": "def",
    }
    audit = audit_index(client, SPEC, chunks, vectors)
    manifest = index_manifest(client, SPEC, embedding_manifest, audit)
    write_index_manifest(tmp_path, manifest)

    assert manifest["server_version"] is None
    assert check_index_manifest(tmp_path, SPEC, embedding_manifest, "local")
    with pytest.raises(FileNotFoundError):
        check_index_manifest(tmp_path, SPEC, embedding_manifest, "server")
    with pytest.raises(ValueError, match="Embeddings changed"):
        check_index_manifest(
            tmp_path, SPEC, dict(embedding_manifest, vectors_sha256="new"), "local"
        )
    with pytest.raises(ValueError, match="another collection"):
        check_index_manifest(
            tmp_path,
            CollectionSpec(name="other", dimension=3),
            embedding_manifest,
            "local",
        )


@pytest.mark.parametrize("mode", ["local", "server"])
def test_official_index_manifest_matches_the_embeddings(mode):
    embeddings_path = (
        embedding_corpus_path(PROJECT_ROOT, DEFAULT_CONFIG) / EMBEDDING_MANIFEST_NAME
    )

    if not index_manifest_path(PROJECT_ROOT, mode).is_file():
        pytest.skip(f"Official {mode} Qdrant index is not built")

    embedding_manifest = json.loads(embeddings_path.read_text(encoding="utf-8"))
    spec = collection_spec(DEFAULT_CONFIG, embedding_manifest["dimension"])
    manifest = check_index_manifest(PROJECT_ROOT, spec, embedding_manifest, mode)

    assert manifest["audit"]["points"] == embedding_manifest["chunk_count"]


def test_running_server_holds_the_full_index():
    """Integration check against the Docker server; skipped when it is down."""
    client = open_client(PROJECT_ROOT, DEFAULT_QDRANT_URL)

    try:
        client.info()
    except Exception:
        client.close()
        pytest.skip("Qdrant server is not running")

    try:
        chunks, vectors, embedding_manifest = load_corpus_embeddings(PROJECT_ROOT)
        spec = collection_spec(DEFAULT_CONFIG, embedding_manifest["dimension"])

        if not client.collection_exists(spec.name):
            pytest.skip("Server collection is not built")

        check_collection(client, spec)
        assert audit_index(client, spec, chunks, vectors)["points"] == len(chunks)
    finally:
        client.close()
