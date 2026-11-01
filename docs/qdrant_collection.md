# MythosGraph Qdrant Collection

**Task:** 4.3 - set up Qdrant and a collection with a documented distance metric

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Decision

**Qdrant runs in `qdrant-client` local mode** (on disk in `data/qdrant/`, ignored by Git, inside the Python process). A Qdrant server is supported through the same code with `--url`.

Reasons:

- Docker Desktop is installed but not running, and running it costs about 1-2 GB of the 8 GB unified memory. EmbeddingGemma already needs about 5.4 GB on MPS while embedding.
- 2131 points is a small collection. Local mode holds all of them in memory, with peak RSS about 300 MB (section 4).
- Switching to a server later is one flag. The collection settings, point IDs and payload stay the same.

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
| HNSW (server only) | m 16, ef_construct 100 | Qdrant defaults; with about 2000 points they cost little memory |
| Payload indexes (server only) | keyword on `source_id`, `content_kind`, `passage_ids` | filters for Task 4.5 (for example body chunks only, or one work) |

Qdrant's `Cosine` distance normalizes vectors when they are stored. Because the stored vectors are already normalized (max norm error 1.2e-7), this changes nothing.

## 3. Points

- **Point ID:** `uuid5(namespace, chunk_id)` with a fixed namespace (`src/mythosgraph/retrieval/qdrant_store.py`). The same chunk always gets the same ID, so reindexing overwrites points instead of duplicating them.
- **Payload** (`payload_schema_version` 1.0): `chunk_id`, `source_id`, `document_id`, `content_kind`, `language`, `passage_ids`, `references`, `sections`, `pages`, `word_count`, `text_sha256`.
- **The text is not stored in Qdrant.** The chunk corpus remains the source of truth for text. A search result is resolved to its text by `chunk_id`, and `text_sha256` confirms that it is the text that was embedded.

## 4. Measurements

Setup (`scripts/setup_qdrant.py`): 1.5 s, peak RSS 149 MB, 20 KB on disk. A second run finds the collection, checks it and leaves it unchanged.

A test load of all 2131 real vectors into a separate local store in the scratch directory (indexing the project collection is Task 4.4):

| Step | Result |
|---|---|
| Upload 2131 points with payload | 1.2 s |
| Reopen from disk | 0.12 s |
| One top-10 query | 6.2 ms |
| Top 10 versus numpy dot product | identical |
| Peak RSS of the whole process | 305 MB |
| Disk | 18 MB |

## 5. Checks

`ensure_collection` creates the collection if it is missing and keeps an existing one with its points. It raises if the dimension or distance differs (and, on a server, the HNSW settings), and `--recreate` drops and rebuilds it. Tests cover the name, stable point IDs, the payload fields, idempotent creation, rejection of a mismatch, recreation, and reopening from disk.

## 6. Schema and migration note

`payload_schema_version` 1.0 is new in Task 4.3, so nothing has to be migrated. `qdrant-client` (1.20.0) was added to the main dependencies.

## 7. Reproduce

```bash
uv run python scripts/setup_qdrant.py
uv run python scripts/setup_qdrant.py --recreate               # drop and rebuild
uv run python scripts/setup_qdrant.py --url http://localhost:6333   # server mode, not tested here
```

Server mode was not run in this task because Docker was not running.
