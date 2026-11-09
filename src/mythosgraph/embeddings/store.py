from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np

from mythosgraph.embeddings.models import CANDIDATES, EmbeddingModelSpec
from mythosgraph.ingestion.validation import sha256_file
from mythosgraph.processing.chunk_pipeline import (
    MANIFEST_PATH,
    audit_chunk_corpus,
    load_corpus_chunks,
    write_json,
)
from mythosgraph.processing.chunking import ChunkRecord

EMBEDDING_SCHEMA_VERSION = "1.0"
EMBEDDINGS_DIRECTORY = "data/embeddings"
CACHE_DIRECTORY = f"{EMBEDDINGS_DIRECTORY}/cache"
CORPUS_DIRECTORY = f"{EMBEDDINGS_DIRECTORY}/corpus"
EMBEDDING_MANIFEST_NAME = "embedding_manifest.json"
VECTORS_NAME = "vectors.npy"
NORM_TOLERANCE = 1e-3

Encoder = Callable[[Sequence[str]], np.ndarray]


@dataclass(frozen=True)
class EmbeddingConfig:
    """Everything that changes a document vector, so it can key the cache.

    Batch size and device change speed and memory, not the model's input, so
    they are recorded in the manifest but are not part of the cache key.
    """

    model: EmbeddingModelSpec
    max_seq_length: int = 1024
    normalize: bool = True

    def to_record(self) -> dict[str, Any]:
        return asdict(self)

    def cache_key(self) -> str:
        record = {
            "model_id": self.model.model_id,
            "revision": self.model.revision,
            "document_prompt_name": self.model.document_prompt_name,
            "max_seq_length": self.max_seq_length,
            "normalize": self.normalize,
        }
        payload = json.dumps(record, sort_keys=True).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:16]


DEFAULT_CONFIG = EmbeddingConfig(model=CANDIDATES["embeddinggemma-2"])


def cache_path(project_root: Path, config: EmbeddingConfig) -> Path:
    return project_root / CACHE_DIRECTORY / f"{config.model.key}__{config.cache_key()}"


def corpus_path(project_root: Path, config: EmbeddingConfig) -> Path:
    return project_root / CORPUS_DIRECTORY / config.model.key


def load_cache(directory: Path) -> dict[str, np.ndarray]:
    """Cached vectors by ``text_sha256``; empty if no cache exists yet."""
    keys_path = directory / "text_sha256.json"

    if not keys_path.is_file():
        return {}

    keys = json.loads(keys_path.read_text(encoding="utf-8"))
    vectors = np.load(directory / VECTORS_NAME)

    if len(keys) != len(vectors) or len(set(keys)) != len(keys):
        raise ValueError(f"Embedding cache is inconsistent: {directory}")

    return dict(zip(keys, vectors, strict=True))


def save_cache(directory: Path, cache: dict[str, np.ndarray]) -> None:
    keys = sorted(cache)
    directory.mkdir(parents=True, exist_ok=True)
    np.save(directory / VECTORS_NAME, np.stack([cache[key] for key in keys]))
    write_json(directory / "text_sha256.json", keys)


def load_sentence_transformer(config: EmbeddingConfig, device: str = "mps") -> Any:
    """Load the pinned model offline from the local Hugging Face cache."""
    from sentence_transformers import SentenceTransformer

    model_path = os.getenv("MYTHOSGRAPH_EMBEDDING_PATH") or config.model.model_id
    model = SentenceTransformer(
        model_path,
        device=device,
        revision=None if model_path != config.model.model_id else config.model.revision,
        local_files_only=True,
    )
    # EmbeddingGemma's config has no real limit; set one explicitly.
    model.max_seq_length = config.max_seq_length
    return model


def normalize_rows(vectors: np.ndarray) -> np.ndarray:
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def document_encoder(
    model: Any, config: EmbeddingConfig, batch_size: int = 8
) -> Encoder:
    def encode(texts: Sequence[str]) -> np.ndarray:
        vectors = model.encode(
            list(texts),
            batch_size=batch_size,
            prompt_name=config.model.document_prompt_name,
            normalize_embeddings=False,
            convert_to_numpy=True,
        ).astype(np.float32)
        # The model runs in bfloat16; normalizing there leaves norms off by up
        # to 0.4%, so normalize after the cast to float32.
        return normalize_rows(vectors) if config.normalize else vectors

    return encode


def query_encoder(model: Any, config: EmbeddingConfig) -> Encoder:
    """Encode search queries the same way as documents, with the query prompt."""

    def encode(texts: Sequence[str]) -> np.ndarray:
        vectors = model.encode(
            list(texts),
            prompt=config.model.query_prompt,
            prompt_name=config.model.query_prompt_name,
            normalize_embeddings=False,
            convert_to_numpy=True,
        ).astype(np.float32)
        return normalize_rows(vectors) if config.normalize else vectors

    return encode


def build_corpus_embeddings(
    project_root: Path,
    config: EmbeddingConfig,
    encode: Encoder,
    run_details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Embed every chunk not already cached, then write vectors and manifest.

    Rows of the corpus matrix follow chunk manifest order. Identical texts
    share one cache entry, so they are encoded once.
    """
    audit_chunk_corpus(project_root)
    chunks = load_corpus_chunks(project_root)
    directory = cache_path(project_root, config)
    cache = load_cache(directory)

    texts = {chunk["text_sha256"]: chunk["text"] for chunk in chunks}
    missing = [(key, texts[key]) for key in sorted(texts) if key not in cache]

    if missing:
        vectors = encode([text for _, text in missing])

        if len(vectors) != len(missing):
            raise ValueError("Encoder returned the wrong number of vectors")

        for (key, _), vector in zip(missing, vectors, strict=True):
            cache[key] = np.asarray(vector, dtype=np.float32)

        save_cache(directory, cache)

    matrix = np.stack([cache[chunk["text_sha256"]] for chunk in chunks])
    output = corpus_path(project_root, config)
    output.mkdir(parents=True, exist_ok=True)
    np.save(output / VECTORS_NAME, matrix)

    manifest = {
        "embedding_schema_version": EMBEDDING_SCHEMA_VERSION,
        "config": config.to_record(),
        "cache_key": config.cache_key(),
        "chunk_manifest_sha256": sha256_file(project_root / MANIFEST_PATH),
        "chunk_count": len(chunks),
        "unique_texts": len({chunk["text_sha256"] for chunk in chunks}),
        "dimension": int(matrix.shape[1]),
        "dtype": str(matrix.dtype),
        "vectors_path": str((output / VECTORS_NAME).relative_to(project_root)),
        "vectors_sha256": sha256_file(output / VECTORS_NAME),
        "newly_encoded_texts": len(missing),
        "run": run_details or {},
        "rows": [
            {"chunk_id": chunk["chunk_id"], "text_sha256": chunk["text_sha256"]}
            for chunk in chunks
        ],
    }
    write_json(output / EMBEDDING_MANIFEST_NAME, manifest)
    return manifest


def load_corpus_embeddings(
    project_root: Path, config: EmbeddingConfig = DEFAULT_CONFIG
) -> tuple[list[ChunkRecord], np.ndarray, dict[str, Any]]:
    """Audited chunks, their vectors in the same order, and the manifest."""
    manifest = audit_corpus_embeddings(project_root, config)
    chunks = load_corpus_chunks(project_root)
    vectors = np.load(project_root / manifest["vectors_path"])
    return chunks, vectors, manifest


def audit_corpus_embeddings(
    project_root: Path, config: EmbeddingConfig = DEFAULT_CONFIG
) -> dict[str, Any]:
    """Check the stored vectors against the current chunk corpus and config."""
    manifest_path = corpus_path(project_root, config) / EMBEDDING_MANIFEST_NAME

    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing embedding manifest: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("embedding_schema_version") != EMBEDDING_SCHEMA_VERSION:
        raise ValueError(f"Embedding schema must be {EMBEDDING_SCHEMA_VERSION}")
    if manifest["cache_key"] != config.cache_key():
        raise ValueError("Embeddings were built with a different model config")
    if manifest["chunk_manifest_sha256"] != sha256_file(project_root / MANIFEST_PATH):
        raise ValueError("Chunk corpus changed; run scripts/build_embeddings.py")

    audit_chunk_corpus(project_root)
    chunks = load_corpus_chunks(project_root)
    expected_rows = [
        {"chunk_id": chunk["chunk_id"], "text_sha256": chunk["text_sha256"]}
        for chunk in chunks
    ]

    if manifest["rows"] != expected_rows or manifest["chunk_count"] != len(chunks):
        raise ValueError("Embedding rows do not match the chunk corpus order")

    vectors_path = project_root / manifest["vectors_path"]

    if sha256_file(vectors_path) != manifest["vectors_sha256"]:
        raise ValueError("Embedding vectors hash mismatch")

    vectors = np.load(vectors_path)

    if vectors.shape != (len(chunks), manifest["dimension"]):
        raise ValueError(f"Embedding matrix has shape {vectors.shape}")
    if vectors.dtype != np.float32:
        raise ValueError(f"Embedding vectors must be float32, not {vectors.dtype}")
    if not np.isfinite(vectors).all():
        raise ValueError("Embedding vectors contain NaN or infinity")

    norm_error = float(np.abs(np.linalg.norm(vectors, axis=1) - 1).max())

    if config.normalize and norm_error > NORM_TOLERANCE:
        raise ValueError(f"Vectors are not unit length (max error {norm_error})")

    # Identical texts must have identical vectors.
    first_row: dict[str, int] = {}

    for row, chunk in enumerate(chunks):
        first = first_row.setdefault(chunk["text_sha256"], row)

        if not np.array_equal(vectors[first], vectors[row]):
            raise ValueError(
                f"Duplicate text has different vectors: {chunk['chunk_id']}"
            )

    return manifest
