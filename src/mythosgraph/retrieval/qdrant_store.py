from __future__ import annotations

import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient, models

from mythosgraph.embeddings.store import DEFAULT_CONFIG, EmbeddingConfig
from mythosgraph.processing.chunking import ChunkRecord

QDRANT_PATH = "data/qdrant"
# The Docker server from docker-compose.yml; local mode is for tests and offline use.
DEFAULT_QDRANT_URL = "http://localhost:6333"
PAYLOAD_SCHEMA_VERSION = "1.0"
# Fixed namespace so a chunk_id always maps to the same point ID.
POINT_ID_NAMESPACE = uuid.UUID("6f1d2a4e-8c3b-5e7f-9a10-4d2c6b8e0f13")
PAYLOAD_FIELDS = (
    "chunk_id",
    "source_id",
    "document_id",
    "content_kind",
    "language",
    "passage_ids",
    "references",
    "sections",
    "pages",
    "word_count",
    "text_sha256",
)
# Filter fields for Task 4.5; indexes only take effect on a Qdrant server.
KEYWORD_INDEX_FIELDS = ("source_id", "content_kind", "passage_ids")


@dataclass(frozen=True)
class CollectionSpec:
    """Qdrant collection settings, derived from the embedding config.

    The name carries the model key and cache key, so vectors from another
    model or config can never land in the same collection.
    """

    name: str
    dimension: int
    distance: str = "Cosine"
    hnsw_m: int = 16
    hnsw_ef_construct: int = 100

    def to_record(self) -> dict[str, Any]:
        return asdict(self)

    def vector_params(self) -> models.VectorParams:
        return models.VectorParams(
            size=self.dimension, distance=models.Distance(self.distance)
        )


def collection_spec(
    config: EmbeddingConfig = DEFAULT_CONFIG, dimension: int = 768
) -> CollectionSpec:
    return CollectionSpec(
        name=f"chunks__{config.model.key}__{config.cache_key()}",
        dimension=dimension,
    )


def point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(POINT_ID_NAMESPACE, chunk_id))


def chunk_payload(chunk: ChunkRecord) -> dict[str, Any]:
    """Citation metadata only; the text stays in the chunk corpus.

    ``text_sha256`` lets a reader check that the corpus text it loads by
    ``chunk_id`` is the text that was embedded.
    """
    payload = {field: chunk[field] for field in PAYLOAD_FIELDS}
    payload["payload_schema_version"] = PAYLOAD_SCHEMA_VERSION
    return payload


def open_client(project_root: Path, url: str | None = None) -> QdrantClient:
    """A Qdrant server if ``url`` is given, else local on-disk mode."""
    if url:
        return QdrantClient(url=url)
    return QdrantClient(path=str(project_root / QDRANT_PATH))


def is_local(client: QdrantClient) -> bool:
    return client.init_options.get("path") is not None


def client_mode(client: QdrantClient) -> str:
    return "local" if is_local(client) else "server"


def collection_settings(client: QdrantClient, name: str) -> dict[str, Any]:
    info = client.get_collection(name)
    vectors = info.config.params.vectors

    if not isinstance(vectors, models.VectorParams):
        raise ValueError(f"Collection {name} must have one unnamed vector")

    return {
        "dimension": vectors.size,
        "distance": vectors.distance.value,
        "hnsw_m": info.config.hnsw_config.m,
        "hnsw_ef_construct": info.config.hnsw_config.ef_construct,
        "points": info.points_count or 0,
    }


def check_collection(client: QdrantClient, spec: CollectionSpec) -> dict[str, Any]:
    """Raise if the existing collection does not match the spec."""
    settings = collection_settings(client, spec.name)
    # Local mode neither stores nor uses HNSW settings (search is exact).
    ignored = {"hnsw_m", "hnsw_ef_construct"} if is_local(client) else set()
    expected = {
        key: value
        for key, value in spec.to_record().items()
        if key in settings and key not in ignored
    }
    actual = {key: settings[key] for key in expected}

    if actual != expected:
        raise ValueError(
            f"Collection {spec.name} has settings {actual}, expected {expected}; "
            "recreate it"
        )

    return settings


def ensure_collection(
    client: QdrantClient, spec: CollectionSpec, recreate: bool = False
) -> dict[str, Any]:
    """Create the collection if needed and return its checked settings.

    An existing collection is kept (with its points) when it matches the
    spec. ``recreate`` drops it first.
    """
    if recreate and client.collection_exists(spec.name):
        client.delete_collection(spec.name)

    if not client.collection_exists(spec.name):
        client.create_collection(
            spec.name,
            vectors_config=spec.vector_params(),
            hnsw_config=models.HnswConfigDiff(
                m=spec.hnsw_m, ef_construct=spec.hnsw_ef_construct
            ),
        )

        if not is_local(client):
            for field in KEYWORD_INDEX_FIELDS:
                client.create_payload_index(
                    spec.name, field, models.PayloadSchemaType.KEYWORD
                )

    return check_collection(client, spec)
