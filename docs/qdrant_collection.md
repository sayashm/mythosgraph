# MythosGraph Qdrant Collection

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 4.3 - set up Qdrant and a collection with a documented distance metric

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Decision

**The project's vector store is a Qdrant server in Docker** (`docker-compose.yml`): image `qdrant/qdrant:v1.20.0` pinned by digest, the same version as `qdrant-client` 1.20.0. Ports 6333 (REST and dashboard) and 6334 (gRPC) are bound to `127.0.0.1` only, because the server has no API key. Data lives in `qdrant_storage/` (ignored by Git), the container is limited to 1 GB, and telemetry is off. All scripts use `http://localhost:6333` by default.

Task 4.3 first used `qdrant-client` local mode (on disk in `data/qdrant/`) while Docker was not running. Local mode is kept behind `--local` for tests and offline work; the collection settings, point IDs and payload are the same in both modes.

Memory: the server uses about 520-620 MB with the full index (section 4). Embedding (about 5.4 GB on MPS) should still not run at the same time; stop the server with `docker compose stop qdrant` before a full re-embedding.

What local mode does not do (from the client's own warnings and `meta.json`):

- Search is exact (brute force over all points). The HNSW settings are neither stored nor used.
- Payload indexes have no effect, so they are created only on a server.
- Only one process can open `data/qdrant/` at a time (`.lock`).

## 2. Collection

| Setting | Value | Why |
|---|---|---|
| Name | `chunks__embeddinggemma-2__c366985ea99e93b0` | model key + embedding cache key (`docs/embedding_corpus.md`), so vectors from another model or config cannot mix into it |
| Vector | one unnamed vector, 768 dimensions | read from the audited embedding manifest, not hard-coded in the script |
| Distance | `Cosine` | the model is trained for cosine similarity; the vectors are already unit length, so cosine equals the dot product and the ranking matches Task 4.1/4.2 |
| HNSW (server only) | m 16, ef_construct 100 | Qdrant defaults. Qdrant builds the graph only for segments above its indexing threshold (about 10,000 KB of vectors), so with 2131 points it still searches exactly (`indexed_vectors_count` 0) |
| Payload indexes (server only) | keyword on `source_id`, `content_kind`, `passage_ids` | filters for Task 4.5 (for example body chunks only, or one work) |

Qdrant's `Cosine` distance normalizes vectors when they are stored. Because the stored vectors are already normalized (max norm error 1.2e-7), this changes nothing.

## 3. Points

- **Point ID:** `uuid5(namespace, chunk_id)` with a fixed namespace (`src/mythosgraph/retrieval/qdrant_store.py`). The same chunk always gets the same ID, so reindexing overwrites points instead of duplicating them.
- **Payload** (`payload_schema_version` 1.0): `chunk_id`, `source_id`, `document_id`, `content_kind`, `language`, `passage_ids`, `references`, `sections`, `pages`, `word_count`, `text_sha256`.
- **The text is not stored in Qdrant.** The chunk corpus remains the source of truth for text. A search result is resolved to its text by `chunk_id`, and `text_sha256` confirms that it is the text that was embedded.

## 4. Measurements

Server (Docker, full index of 2131 points from Task 4.4):

| Measure | Result |
|---|---|
| Collection status | green, 4 segments |
| Payload indexes | `source_id`, `content_kind`, `passage_ids`, keyword, 2131 points each |
| Container memory | 617 MB after indexing, 523 MB after a restart (limit 1 GB) |
| Disk | 132 MB in `qdrant_storage/` (mostly the write-ahead log and segment files) |
| One top-10 query from Python | 4.9 ms, same top 10 as a numpy dot product |
| After `docker compose restart` | all 2131 points pass the audit again |

Local mode (Task 4.3, a test load into a separate store): setup 1.5 s and peak RSS 149 MB; with 2131 points, upload 1.2 s, one query 6.2 ms, identical top 10 to numpy, peak RSS 305 MB and 18 MB on disk.

## 5. Checks

`ensure_collection` creates the collection if it is missing and keeps an existing one with its points. It raises if the dimension or distance differs (and, on a server, the HNSW settings), and `--recreate` drops and rebuilds it. Tests cover the name, stable point IDs, the payload fields, idempotent creation, rejection of a mismatch, recreation, and reopening from disk.

## 6. Schema and migration note

`payload_schema_version` 1.0 is new in Task 4.3, so nothing has to be migrated. `qdrant-client` (1.20.0) was added to the main dependencies. Moving to the server needs no data migration: the server collection is built from the same cached embeddings.

## 7. Reproduce

```bash
docker compose up -d qdrant                      # dashboard: http://localhost:6333/dashboard
uv run python scripts/setup_qdrant.py
uv run python scripts/setup_qdrant.py --recreate  # drop and rebuild
uv run python scripts/setup_qdrant.py --local     # on-disk mode in data/qdrant/
docker compose stop qdrant
```
