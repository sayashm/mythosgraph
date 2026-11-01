# MythosGraph Embedding Corpus

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 4.2 - batch embedding with model, version, dimensions and cache

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. What is built

Every chunk of the official chunk corpus (`data/chunks/chunk_manifest.json`, 2131 chunks) is embedded with the model chosen in Task 4.1 (`docs/embedding_benchmark.md`).

| Item | Value |
|---|---|
| Model | `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e` |
| Document prompt | `document` (from the model config); queries use `query` |
| Max input | 1024 tokens, set explicitly (the model config has no real limit; the longest chunk is 544 tokens) |
| Vectors | 768 dimensions, float32, unit length (cosine = dot product) |
| Device / batch | MPS, batch size 8 |
| Chunks / unique texts | 2131 / 2126 (5 texts occur twice and are encoded once) |
| Full run | 347 s encoding + 15 s model load, peak RSS 1.2 GB |
| Cached rerun | 1.3 s, no model loaded, 0 texts encoded |
| Cache key | `c366985ea99e93b0` |
| Vectors SHA-256 | `40955b802d504ac3c5d48f27941dc6ba0b0605cd8259b0d4f25d37cb17e1803a` |

Code: `src/mythosgraph/embeddings/store.py`. Scripts: `scripts/build_embeddings.py` and `scripts/validate_embeddings.py`.

## 2. Files (ignored by Git, under `data/embeddings/`)

- `cache/<model key>__<cache key>/vectors.npy` and `text_sha256.json`: one vector per unique chunk text, keyed by `text_sha256`.
- `corpus/<model key>/vectors.npy`: the corpus matrix, one row per chunk in chunk manifest order.
- `corpus/<model key>/embedding_manifest.json`: schema version, full model config, cache key, chunk manifest SHA-256, counts, dimension, dtype, vectors SHA-256, the last run's device, batch size and timing, and the `chunk_id` and `text_sha256` of every row.

## 3. Cache

The cache key is a hash of everything that changes a document vector: model ID, revision, document prompt name, max input length and normalization. Device and batch size are not in the key. They change speed and memory; they also change the bfloat16 rounding slightly (section 5), but not what the model is asked to encode.

On a rerun, only texts whose `text_sha256` is not in the cache are encoded, and the model is loaded only if there is at least one such text. Changing the model, revision, prompt or max length gives a new cache directory, so old and new vectors never mix.

## 4. Validation

`audit_corpus_embeddings` (run by both scripts) rejects the embeddings unless:

- the schema version is 1.0 and the cache key matches the current config;
- the chunk manifest SHA-256 matches the current chunk manifest, and the chunk corpus passes its own audit;
- the rows match the current chunk IDs and text hashes, in order, and the count matches;
- the vectors file matches its SHA-256 and has shape (chunks, dimension), dtype float32 and only finite values;
- every vector has unit length within 1e-3;
- identical texts have identical vectors.

## 5. Numerical notes

- The model runs in bfloat16. Normalizing inside Sentence Transformers left norms between 0.9968 and 1.0039, which the validator rejected. The encoder now normalizes after converting to float32 (max norm error 1.2e-7). The direction does not change (cosine between the two versions of each vector ≥ 0.999999).
- MRR@10 on the 45 benchmark queries, scored with the stored vectors, is 0.738 (Task 4.1 measured 0.744 with the same model). The vectors before the normalization fix give 0.756. Three queries change rank by one or two places. bfloat16 rounding depends on batch composition (Task 4.1 batched chunks in corpus order, this build in hash order), so this metric moves by about ±0.01 between runs. That is much smaller than the 0.074 gap to Qwen3 or the bootstrap intervals, so the Task 4.1 choice stands.
- Because of this, a fresh build on another device or batch size will not reproduce the vectors SHA-256 bit for bit. The cache is what makes the vectors reproducible: as long as it is kept, reruns give identical files.

## 6. Schema and migration note

`embedding_schema_version` 1.0 is new in Task 4.2. Nothing existed before it, so nothing has to be migrated. A future change to the manifest fields must bump the version; the validator rejects any other version.

`pillow` and `torchvision` moved from the optional `benchmark` dependency group to the main dependencies, because EmbeddingGemma-2 cannot load without them. The `benchmark` group was removed.

## 7. Limitations

- The manifest's `run` field describes the latest run. After a fully cached rerun it shows no timing; the full-run numbers are in section 1.
- Only document vectors are stored. Queries are encoded at search time (Task 4.5).
- Qdrant is not involved yet (Task 4.3).

## 8. Reproduce

```bash
HF_HUB_OFFLINE=1 uv run python scripts/build_embeddings.py
uv run python scripts/validate_embeddings.py
```
