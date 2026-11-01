from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from qdrant_client import QdrantClient, models

from mythosgraph.processing.chunking import ChunkRecord
from mythosgraph.retrieval.qdrant_store import CollectionSpec

DEFAULT_TOP_K = 10


def search_filter(
    source_ids: Sequence[str] | None = None,
    content_kinds: Sequence[str] | None = None,
) -> models.Filter | None:
    """Restrict a search to some sources and/or content kinds (body, note)."""
    conditions = [
        models.FieldCondition(key=key, match=models.MatchAny(any=list(values)))
        for key, values in (("source_id", source_ids), ("content_kind", content_kinds))
        if values
    ]
    return models.Filter(must=conditions) if conditions else None


def semantic_search(
    client: QdrantClient,
    spec: CollectionSpec,
    chunks_by_id: Mapping[str, ChunkRecord],
    query_vector: np.ndarray,
    top_k: int = DEFAULT_TOP_K,
    source_ids: Sequence[str] | None = None,
    content_kinds: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    """Top-k chunks for one query vector, resolved to their corpus text.

    Qdrant holds no text, so each hit is looked up by ``chunk_id``; the text
    hash in the payload must match, or the index is stale.
    """
    hits = client.query_points(
        spec.name,
        query=np.asarray(query_vector, dtype=np.float32).tolist(),
        query_filter=search_filter(source_ids, content_kinds),
        limit=top_k,
        with_payload=True,
    ).points
    results = []

    for rank, hit in enumerate(hits, 1):
        payload = hit.payload or {}
        chunk = chunks_by_id.get(payload.get("chunk_id", ""))

        if chunk is None or chunk["text_sha256"] != payload.get("text_sha256"):
            raise ValueError(
                f"Search hit {hit.id} does not match the chunk corpus; reindex"
            )

        results.append(
            {
                "rank": rank,
                "score": float(hit.score),
                "chunk_id": chunk["chunk_id"],
                "source_id": chunk["source_id"],
                "content_kind": chunk["content_kind"],
                "passage_ids": chunk["passage_ids"],
                "references": chunk["references"],
                "pages": chunk["pages"],
                "text_sha256": chunk["text_sha256"],
                "text": chunk["text"],
            }
        )

    return results
