# MythosGraph Qdrant Index

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 4.4 - indexing with metadata and duplicate/count checks

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Result

| Item | Value |
|---|---|
| Collection | `chunks__embeddinggemma-2__c366985ea99e93b0` on the Docker server (`docs/qdrant_collection.md`); also built in local mode |
| Points | 2131, one per chunk, 2131 unique chunk IDs |
| Source of vectors | `data/embeddings/corpus/embeddinggemma-2/vectors.npy`, SHA-256 `40955b80…803a` |
| Chunk manifest | SHA-256 `957b77d3…` |
| Indexing, server | 0.8 s (3.0 s for the whole script) |
| Reindexing, server | 0.7 s, still 2131 points, 0 stale points |
| Validation after a container restart | pass, max vector difference 1.5e-8 |
| Indexing, local mode | 1.1 s, peak RSS 220 MB; reindexing 1.4 s; 17 MB in `data/qdrant/` |

The five chunk texts that occur twice in the corpus (`docs/embedding_corpus.md`) have different chunk IDs, so each still gets its own point.

Code: `src/mythosgraph/retrieval/qdrant_index.py`. Scripts: `scripts/index_qdrant.py` and `scripts/validate_qdrant_index.py`.

## 2. How indexing works

1. Load the audited chunks and vectors (`load_corpus_embeddings`), which reruns the chunk and embedding audits.
2. Create or check the collection (`ensure_collection`).
3. Upsert every chunk in batches of 256. The point ID is `uuid5(chunk_id)` and the payload is `chunk_payload` (citation metadata and `text_sha256`, no text). Because IDs are stable, an upsert overwrites the existing point instead of adding a new one.
4. Delete points whose IDs are not current chunks (for example after rechunking).
5. Audit, then write `data/index/qdrant_<mode>_index_manifest.json` (ignored by Git), one per mode (`server` or `local`). It also records where the index lives and the server version (1.20.0), so a local index never vouches for the server, or the reverse.

## 3. Checks

`audit_index` reads every point back, with payload and vector, and rejects the index unless:

- the exact point count equals the chunk count;
- every point ID belongs to a current chunk, no ID appears twice, and every chunk has a point;
- every payload equals `chunk_payload` of the current chunk, so changed pages, references or text hashes are caught;
- every stored vector equals the embedding row within 1e-5. Qdrant re-normalizes Cosine vectors when they are stored, and the measured difference is at most 4e-8.

Before indexing, duplicate chunk IDs and vectors with the wrong shape are rejected.

`check_index_manifest` (used by the validator) also rejects an index whose manifest names another collection, or was built from other embedding vectors than the current ones (by SHA-256).

## 4. Schema and migration note

`index_schema_version` 1.0 (the index manifest) is new in Task 4.4, so nothing has to be migrated. The point payload is unchanged (`payload_schema_version` 1.0 from Task 4.3). The `mode`, `location` and `server_version` fields and the per-mode file name were added before the branch was merged, while nothing read the manifest yet, so the version stays 1.0; the earlier local manifest was renamed to `qdrant_local_index_manifest.json`.

## 5. Limitations

- The server has no API key; it is reachable only from this laptop (`127.0.0.1`).
- The manifest's `last_changes` describes the latest run only.
- Search quality is not measured here; top-k semantic search on the sample questions is Task 4.5.

## 6. Reproduce

```bash
docker compose up -d qdrant
uv run python scripts/index_qdrant.py              # --recreate rebuilds from empty, --local uses on-disk mode
uv run python scripts/validate_qdrant_index.py
```

`tests/test_qdrant_index.py` also audits the running server's collection and is skipped when the server is down.
