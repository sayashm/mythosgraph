import dataclasses
import hashlib
from pathlib import Path

import numpy as np
import pytest

from mythosgraph.embeddings import store
from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    EMBEDDING_MANIFEST_NAME,
    audit_corpus_embeddings,
    build_corpus_embeddings,
    corpus_path,
)
from mythosgraph.processing.chunk_pipeline import MANIFEST_PATH

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DIMENSION = 4


def make_chunk(index: int, text: str) -> dict:
    return {
        "chunk_id": f"source:{index}:chunk",
        "text": text,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


class FakeEncoder:
    """Deterministic unit vectors; records every text it is asked to encode."""

    def __init__(self, normalize: bool = True):
        self.normalize = normalize
        self.calls: list[list[str]] = []

    def __call__(self, texts):
        self.calls.append(list(texts))
        vectors = np.array(
            [[len(text), text.count("a") + 1, 1.0, 2.0] for text in texts],
            dtype=np.float32,
        )
        if self.normalize:
            vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    """A fake chunk corpus; returns a function that replaces its chunks."""
    chunks: list[dict] = []

    def set_chunks(texts: list[str]) -> None:
        chunks[:] = [make_chunk(index, text) for index, text in enumerate(texts)]
        manifest = tmp_path / MANIFEST_PATH
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text("|".join(texts), encoding="utf-8")

    monkeypatch.setattr(store, "audit_chunk_corpus", lambda root: {})
    monkeypatch.setattr(store, "load_corpus_chunks", lambda root: list(chunks))
    return set_chunks


def test_cache_key_tracks_inputs_that_change_vectors():
    key = DEFAULT_CONFIG.cache_key()
    other_revision = dataclasses.replace(
        DEFAULT_CONFIG,
        model=dataclasses.replace(DEFAULT_CONFIG.model, revision="other"),
    )

    assert key == dataclasses.replace(DEFAULT_CONFIG).cache_key()
    assert other_revision.cache_key() != key
    assert dataclasses.replace(DEFAULT_CONFIG, max_seq_length=512).cache_key() != key
    assert dataclasses.replace(DEFAULT_CONFIG, normalize=False).cache_key() != key


def test_build_encodes_each_new_text_once_and_reuses_the_cache(tmp_path, corpus):
    corpus(["alpha", "beta", "alpha"])
    encoder = FakeEncoder()
    manifest = build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, encoder)

    assert sorted(encoder.calls[0]) == ["alpha", "beta"]
    assert manifest["chunk_count"] == 3
    assert manifest["unique_texts"] == 2
    assert manifest["dimension"] == DIMENSION
    assert [row["chunk_id"] for row in manifest["rows"]] == [
        "source:0:chunk",
        "source:1:chunk",
        "source:2:chunk",
    ]

    rerun = build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, encoder)
    assert len(encoder.calls) == 1
    assert rerun["newly_encoded_texts"] == 0
    assert rerun["vectors_sha256"] == manifest["vectors_sha256"]

    corpus(["alpha", "beta", "gamma"])
    build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, encoder)
    assert encoder.calls[1] == ["gamma"]

    vectors = np.load(corpus_path(tmp_path, DEFAULT_CONFIG) / "vectors.npy")
    assert np.allclose(vectors[2], FakeEncoder()(["gamma"])[0])
    audit_corpus_embeddings(tmp_path, DEFAULT_CONFIG)


def test_audit_rejects_a_changed_corpus(tmp_path, corpus):
    corpus(["alpha", "beta"])
    build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, FakeEncoder())
    corpus(["alpha", "beta", "gamma"])

    with pytest.raises(ValueError, match="Chunk corpus changed"):
        audit_corpus_embeddings(tmp_path, DEFAULT_CONFIG)


def test_audit_rejects_tampered_vectors_and_another_config(tmp_path, corpus):
    corpus(["alpha", "beta"])
    build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, FakeEncoder())
    vectors_path = corpus_path(tmp_path, DEFAULT_CONFIG) / "vectors.npy"
    np.save(vectors_path, np.zeros((2, DIMENSION), dtype=np.float32))

    with pytest.raises(ValueError, match="hash mismatch"):
        audit_corpus_embeddings(tmp_path, DEFAULT_CONFIG)

    other = dataclasses.replace(DEFAULT_CONFIG, max_seq_length=512)

    with pytest.raises(ValueError, match="different model config"):
        audit_corpus_embeddings(tmp_path, other)


def test_audit_rejects_vectors_that_are_not_unit_length(tmp_path, corpus):
    corpus(["alpha", "beta"])
    build_corpus_embeddings(tmp_path, DEFAULT_CONFIG, FakeEncoder(normalize=False))

    with pytest.raises(ValueError, match="not unit length"):
        audit_corpus_embeddings(tmp_path, DEFAULT_CONFIG)


def test_official_embeddings_match_the_chunk_corpus():
    manifest_path = corpus_path(PROJECT_ROOT, DEFAULT_CONFIG) / EMBEDDING_MANIFEST_NAME

    if not manifest_path.is_file():
        pytest.skip("Official embeddings are not built")

    manifest = audit_corpus_embeddings(PROJECT_ROOT, DEFAULT_CONFIG)

    assert manifest["dimension"] == 768
    assert manifest["config"]["model"]["revision"] == DEFAULT_CONFIG.model.revision
