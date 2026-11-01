from __future__ import annotations

import json
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from qdrant_client import QdrantClient, models

from mythosgraph.processing.chunk_pipeline import write_json
from mythosgraph.processing.chunking import ChunkRecord
from mythosgraph.retrieval.qdrant_store import (
    PAYLOAD_SCHEMA_VERSION,
    CollectionSpec,
    chunk_payload,
    client_mode,
    is_local,
    point_id,
)

INDEX_DIRECTORY = "data/index"
INDEX_SCHEMA_VERSION = "1.0"
UPSERT_BATCH_SIZE = 256
SCROLL_PAGE_SIZE = 512
# Qdrant re-normalizes Cosine vectors on insert; float32 rounding stays tiny.
VECTOR_TOLERANCE = 1e-5


def expected_point_ids(chunks: Sequence[ChunkRecord]) -> list[str]:
    ids = [point_id(chunk["chunk_id"]) for chunk in chunks]

    if len(set(ids)) != len(ids):
        raise ValueError("Chunk IDs must be unique to give unique point IDs")

    return ids


def scroll_points(
    client: QdrantClient, name: str, with_data: bool = False
) -> Iterator[models.Record]:
    """All points of a collection; payloads and vectors only if asked."""
    offset = None

    while True:
        points, offset = client.scroll(
            name,
            limit=SCROLL_PAGE_SIZE,
            offset=offset,
            with_payload=with_data,
            with_vectors=with_data,
        )
        yield from points

        if offset is None:
            return


def index_chunks(
    client: QdrantClient,
    spec: CollectionSpec,
    chunks: Sequence[ChunkRecord],
    vectors: np.ndarray,
) -> dict[str, int]:
    """Upsert one point per chunk and delete points no longer in the corpus.

    Point IDs come from ``chunk_id``, so rerunning overwrites instead of
    duplicating.
    """
    if len(chunks) != len(vectors) or vectors.shape[1] != spec.dimension:
        raise ValueError(
            f"Expected {len(chunks)} vectors of dimension {spec.dimension}, "
            f"got {vectors.shape}"
        )

    ids = expected_point_ids(chunks)
    stale = sorted(
        {str(point.id) for point in scroll_points(client, spec.name)} - set(ids)
    )

    for start in range(0, len(chunks), UPSERT_BATCH_SIZE):
        end = start + UPSERT_BATCH_SIZE
        client.upsert(
            spec.name,
            [
                models.PointStruct(
                    id=ids[row],
                    vector=vectors[row].tolist(),
                    payload=chunk_payload(chunks[row]),
                )
                for row in range(start, min(end, len(chunks)))
            ],
            wait=True,
        )

    if stale:
        client.delete(
            spec.name, points_selector=models.PointIdsList(points=stale), wait=True
        )

    return {"upserted": len(chunks), "deleted": len(stale)}


def audit_index(
    client: QdrantClient,
    spec: CollectionSpec,
    chunks: Sequence[ChunkRecord],
    vectors: np.ndarray,
) -> dict[str, Any]:
    """Every chunk has exactly one point with its current payload and vector."""
    ids = expected_point_ids(chunks)
    rows = {point: row for row, point in enumerate(ids)}
    count = client.count(spec.name, exact=True).count

    if count != len(chunks):
        raise ValueError(f"Collection has {count} points, corpus has {len(chunks)}")

    seen: set[str] = set()
    max_vector_error = 0.0

    for point in scroll_points(client, spec.name, with_data=True):
        key = str(point.id)

        if key not in rows:
            raise ValueError(f"Point {key} is not a current chunk")
        if key in seen:
            raise ValueError(f"Duplicate point {key}")
        seen.add(key)

        row = rows[key]

        if point.payload != chunk_payload(chunks[row]):
            raise ValueError(f"Payload is stale for {chunks[row]['chunk_id']}")

        error = float(np.abs(np.asarray(point.vector) - vectors[row]).max())
        max_vector_error = max(max_vector_error, error)

        if error > VECTOR_TOLERANCE:
            raise ValueError(f"Vector differs for {chunks[row]['chunk_id']}: {error}")

    if seen != set(ids):
        raise ValueError(f"{len(set(ids) - seen)} chunks have no point")

    return {
        "points": count,
        "unique_chunk_ids": len(seen),
        "max_vector_error": max_vector_error,
    }


def index_manifest(
    client: QdrantClient,
    spec: CollectionSpec,
    embedding_manifest: dict[str, Any],
    audit: dict[str, Any],
    changes: dict[str, int] | None = None,
) -> dict[str, Any]:
    return {
        "index_schema_version": INDEX_SCHEMA_VERSION,
        "payload_schema_version": PAYLOAD_SCHEMA_VERSION,
        "mode": client_mode(client),
        "location": client.init_options.get("path") or client.init_options["url"],
        "server_version": None if is_local(client) else client.info().version,
        "collection": spec.to_record(),
        "embedding_cache_key": embedding_manifest["cache_key"],
        "embedding_vectors_sha256": embedding_manifest["vectors_sha256"],
        "chunk_manifest_sha256": embedding_manifest["chunk_manifest_sha256"],
        "audit": audit,
        "last_changes": changes or {},
    }


def index_manifest_path(project_root: Path, mode: str) -> Path:
    """One manifest per mode, so a local index never vouches for the server."""
    return project_root / INDEX_DIRECTORY / f"qdrant_{mode}_index_manifest.json"


def write_index_manifest(project_root: Path, manifest: dict[str, Any]) -> Path:
    file_path = index_manifest_path(project_root, manifest["mode"])
    write_json(file_path, manifest)
    return file_path


def check_index_manifest(
    project_root: Path,
    spec: CollectionSpec,
    embedding_manifest: dict[str, Any],
    mode: str,
) -> dict[str, Any]:
    """The recorded index must come from the current embeddings."""
    file_path = index_manifest_path(project_root, mode)

    if not file_path.is_file():
        raise FileNotFoundError(f"Missing index manifest: {file_path}")

    manifest = json.loads(file_path.read_text(encoding="utf-8"))

    if manifest.get("index_schema_version") != INDEX_SCHEMA_VERSION:
        raise ValueError(f"Index schema must be {INDEX_SCHEMA_VERSION}")
    if manifest["collection"] != spec.to_record():
        raise ValueError("Index manifest describes another collection")
    if manifest["embedding_vectors_sha256"] != embedding_manifest["vectors_sha256"]:
        raise ValueError("Embeddings changed; run scripts/index_qdrant.py")

    return manifest
