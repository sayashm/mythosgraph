# MythosGraph Qdrant Index

**Task:** 4.4 - indexing with metadata and duplicate/count checks

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Result

| Item | Value |
|---|---|
| Collection | `chunks__embeddinggemma-2__c366985ea99e93b0` (local mode, `docs/qdrant_collection.md`) |
| Points | 2131, one per chunk, 2131 unique chunk IDs |
| Source of vectors | `data/embeddings/corpus/embeddinggemma-2/vectors.npy`, SHA-256 `40955b80…803a` |
| Chunk manifest | SHA-256 `957b77d3…` |
| Indexing | 1.1 s, peak RSS 220 MB (whole script) |
| Reindexing | 1.4 s, still 2131 points, 0 stale points |
| Validation after reopening | 1.7 s, max vector difference 0.0 |
| Disk | 17 MB in `data/qdrant/` |

The five chunk texts that occur twice in the corpus (`docs/embedding_corpus.md`) have different chunk IDs, so each still gets its own point.

Code: `src/mythosgraph/retrieval/qdrant_index.py`. Scripts: `scripts/index_qdrant.py` and `scripts/validate_qdrant_index.py`.

## 2. How indexing works

1. Load the audited chunks and vectors (`load_corpus_embeddings`), which reruns the chunk and embedding audits.
2. Create or check the collection (`ensure_collection`).
3. Upsert every chunk in batches of 256. The point ID is `uuid5(chunk_id)` and the payload is `chunk_payload` (citation metadata and `text_sha256`, no text). Because IDs are stable, an upsert overwrites the existing point instead of adding a new one.
4. Delete points whose IDs are not current chunks (for example after rechunking).
5. Audit, then write `data/index/qdrant_index_manifest.json` (ignored by Git).

## 3. Checks

`audit_index` reads every point back, with payload and vector, and rejects the index unless:

- the exact point count equals the chunk count;
- every point ID belongs to a current chunk, no ID appears twice, and every chunk has a point;
- every payload equals `chunk_payload` of the current chunk, so changed pages, references or text hashes are caught;
- every stored vector equals the embedding row within 1e-5. Qdrant re-normalizes Cosine vectors when they are stored, and the measured difference is at most 4e-8.

Before indexing, duplicate chunk IDs and vectors with the wrong shape are rejected.

`check_index_manifest` (used by the validator) also rejects an index whose manifest names another collection, or was built from other embedding vectors than the current ones (by SHA-256).

## 4. Schema and migration note

`index_schema_version` 1.0 (the index manifest) is new in Task 4.4, so nothing has to be migrated. The point payload is unchanged (`payload_schema_version` 1.0 from Task 4.3).

## 5. Limitations

- Only local mode was run. On a server the same code applies, and the payload indexes from Task 4.3 are created there.
- The manifest's `last_changes` describes the latest run only.
- Search quality is not measured here; top-k semantic search on the sample questions is Task 4.5.

## 6. Reproduce

```bash
uv run python scripts/index_qdrant.py              # add --recreate to rebuild from empty
uv run python scripts/validate_qdrant_index.py
```
