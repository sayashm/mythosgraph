# MythosGraph Semantic Search

**Task:** 4.5 - top-k semantic search on the sample questions

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Result

Search runs through the Qdrant server (`docker-compose.yml`, `docs/qdrant_collection.md`). On the 45 labelled questions it gives exactly the same rankings as a numpy dot product over the stored vectors (top 10 identical for 45 of 45 questions, same metrics). It is fast enough that query encoding, not Qdrant, sets the latency.

Strict metrics, 45 questions, over the three labelled Perseus TEI sources:

| Setting | Chunks searched | MRR@10 | hit@1 | hit@5 | hit@10 | nDCG@10 | Label recall@10 | Search (top 10) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All chunks (body and notes) | 1375 | 0.738 | 0.600 | 0.911 | 0.956 | 0.604 | 0.868 | 7.5 ms |
| **Body chunks only** | 430 | **0.782** | **0.667** | **0.933** | 0.956 | **0.653** | 0.868 | 3.3 ms |

Query encoding takes a median 51 ms on MPS, after the model has loaded (about 15 s).

The "all chunks" row reproduces the Task 4.2 check exactly (MRR@10 0.738). This confirms that the Qdrant path, the stored vectors and the query encoder agree.

**Body only is better.** Paired bootstrap of MRR@10, body only minus all chunks: +0.043, 95% CI 0.011 to 0.084. Eight questions improve and none get worse; each moves up one to five ranks because a note no longer sits above the body passage. By work, MRR@10 rises from 0.620 to 0.673 (Theogony), 0.778 to 0.803 (Library) and 0.803 to 0.875 (Epitome). The labels are body passages, so this measures finding the story itself; notes can still be useful as extra context.

**Recommendation for Task 4.6:** retrieve body chunks first (`content_kinds=["body"]`), and add notes only if they belong to the retrieved passages.

The same two questions as in Task 4.1 are still missed by both settings: q27 (first humans shaped from water and earth) and q34 (Sisyphus asked only as "the founder of Corinth").

## 2. How search works

`src/mythosgraph/retrieval/search.py`:

1. Encode the question with `query_encoder` (`src/mythosgraph/embeddings/store.py`): same pinned model and revision, the model's `query` prompt, normalized in float32 like the documents.
2. Query the collection with an optional filter on `source_id` and/or `content_kind` (keyword payload indexes on the server).
3. Resolve every hit to its chunk in the chunk corpus by `chunk_id`. Qdrant holds no text. If the chunk is missing or its `text_sha256` differs from the payload, search raises an error, because the index is stale.
4. Return rank, score, chunk ID, source, content kind, passage IDs, references, pages and text.

For evaluation, the whole ranking is requested (`top_k` = number of searched chunks), because nDCG's ideal ordering counts every relevant chunk. Normal searches ask for the top k only.

## 3. Sample questions over the full corpus (all six sources)

`scripts/search.py "Who killed the Nemean lion and how?" --top-k 4`:

| Rank | Score | Source | Reference |
|---:|---:|---|---|
| 1 | 0.821 | Frazer Library PDF | PDF page 251 (printed page 187) |
| 2 | 0.794 | Library XML | Library 2.5.1 |
| 3 | 0.766 | Library XML | Library 2.5.1 (next chunk) |
| 4 | 0.762 | Theogony TXT (Evelyn-White) | Theogony lines 306-332 |

`scripts/search.py "Why was Prometheus punished?" --top-k 4 --body-only`:

| Rank | Score | Source | Reference |
|---:|---:|---|---|
| 1 | 0.825 | Library XML | Library 1.7.1, 1.7.2 |
| 2 | 0.790 | Frazer Library PDF | PDF page 117 |
| 3 | 0.781 | Theogony TXT (Evelyn-White) | Theogony lines 507-543 |
| 4 | 0.780 | Theogony XML | Theogony lines 520-530 |

Every result is a correct passage. On the full corpus, though, the parallel versions of one text (Library XML and Frazer PDF, Theogony XML and TXT) take several of the top slots with the same story. Task 4.6 should group results by work and passage, or prefer one version per work, so the context is not filled with duplicates.

## 4. Checks

- `tests/test_search.py` covers the filter, cosine ranking and text resolution, top-k and filters, rejection of a missing or changed chunk, and the query encoder's prompt and float32 normalization. A live-server test searches three stored vectors and expects each one's own text at rank 1 with score 1.0 (skipped when the server is down).
- `scripts/evaluate_search.py` writes `data/benchmarks/vector_search/search_eval_report.json` (ignored by Git). It holds both settings, the per-query metrics, the numpy cross-check, the timings, the bootstrap, and the hashes of the query set and the embedding vectors.

## 5. Limitations

- The 45 questions were written and labelled by one annotator, and they only cover the three TEI sources. Results for the TXT and PDF versions are only checked by hand (section 3).
- Latency was measured once, on a laptop that was doing other work.
- No reranking, hybrid lexical search or graph expansion yet (Phase 7).

## 6. Reproduce

```bash
docker compose up -d qdrant
HF_HUB_OFFLINE=1 uv run python scripts/evaluate_search.py
HF_HUB_OFFLINE=1 uv run python scripts/search.py "Why was Prometheus punished?" --body-only
```
