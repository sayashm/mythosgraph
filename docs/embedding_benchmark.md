# MythosGraph Embedding Benchmark

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 4.1 - choose and benchmark a small embedding model on the M1 / 8 GB laptop

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Decision

**Selected for Task 4.2: `google/embeddinggemma-2`** (revision `f9972ac22e696a105c482202646979e33e4b5a1e`, 768 dimensions, cosine on normalized vectors, query prompt `query`, document prompt `document`), run on MPS with **batch size 8**.

**Fallback: `Qwen/Qwen3-embedding-0.6B`** (revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`, 1024 dimensions). Use it if EmbeddingGemma's memory or its extra image dependencies cause problems. On this query set its quality is not measurably worse (see section 4).

Reasons:

- EmbeddingGemma has the best retrieval on every metric: MRR@10 0.744, hit@5 0.911. That is +0.21 MRR over BM25 and +0.26 over bge-small, and both confidence intervals exclude zero.
- It encodes the corpus 2.3x faster than Qwen3 on MPS (6.1 vs 2.7 chunks/s) and answers a single query in 47 ms instead of 98 ms.
- The full corpus (2131 chunks) takes about 6 minutes once. Task 4.2 caches embeddings by `text_sha256`, so this cost is paid only when chunks change.
- bge-small is fast (87 chunks/s) but scores below plain BM25, so it is not a useful dense retriever for this corpus.

Costs we accept:

- EmbeddingGemma-2 is multimodal. Loading it needs `pillow` and `torchvision`. They were an optional `benchmark` group during Task 4.1; Task 4.2 moved them to the main dependencies.
- At batch size 32 it ran out of MPS memory (`kIOGPUCommandBufferCallbackErrorOutOfMemory`). At batch size 8 the MPS driver held about 5.4 GB. Embedding should therefore run alone, not while Qdrant, Neo4j or a browser-heavy session is using memory.

## 2. Setup

| Item | Value |
|---|---|
| Machine | Apple M1, 8 GB unified memory, macOS (Darwin 27) |
| Software | Python 3.12.11, torch 2.15.0, sentence-transformers 6.2.0, transformers 5.22.1 |
| Corpus | official chunk corpus, all 2131 chunks embedded (chunk manifest `957b77d3...`) |
| Scored index | the 1375 chunks of the three Perseus TEI sources (Theogony, Library, Epitome), body and notes |
| Queries | 45 hand-written questions, `data/eval/retrieval_queries.json` (SHA-256 `4818a0c7737f0e3b714ba378f2ec4d83f67435819db8e0a1c8a6c615fe407d60`) |
| Models | loaded offline from the local Hugging Face cache, pinned by revision (`src/mythosgraph/embeddings/models.py`) |
| Baseline | Okapi BM25, k1 1.5, b 0.75, lowercase `\w+` tokens (`src/mythosgraph/retrieval/bm25.py`) |

**Query set.** There are 13 Theogony, 22 Library and 10 Epitome questions. They are paraphrased and often avoid the names used in the source, for example "the lion whose hide no weapon could pierce". Each question is labelled with the body passages that state the answer, and every label was checked by reading the passage text. Labels refer to passage IDs, not chunk IDs, so they survive rechunking.

**Why only the TEI sources are scored.** The Evelyn-White TXT, Heumann PDF and Frazer PDF are other versions of the same texts. If they were in the scored index, a model that returned the right story from an unlabelled version would be counted as wrong. All six sources are still embedded, so the throughput numbers cover the real corpus.

**Metrics.** A chunk is relevant if it contains a labelled passage (*strict*). The *with notes* variant also accepts a Frazer note attached to a labelled passage. The metrics are hit@1/5/10, MRR@10, nDCG@10 (binary) and label recall@10 (share of labelled passages covered in the top 10). The paired bootstrap uses 10,000 resamples of per-query MRR@10 with seed 0.

**Isolation.** Each model runs in its own process (`--worker`), so peak RSS belongs to one model. Timings exclude model loading and an 8-text warm-up. Single-query latency is the median over the 45 queries, encoded one at a time.

## 3. Results

| Method | Device | Batch | Dim | Params | MRR@10 | hit@1 | hit@5 | hit@10 | nDCG@10 | Label recall@10 | MRR@10 with notes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | CPU | - | - | - | 0.536 | 0.400 | 0.733 | 0.844 | 0.453 | 0.747 | 0.581 |
| bge-small-en-v1.5 | MPS | 32 | 384 | 33M | 0.481 | 0.378 | 0.644 | 0.689 | 0.399 | 0.614 | 0.571 |
| **embeddinggemma-2** | MPS | 8 | 768 | 744M | **0.744** | **0.622** | **0.911** | **0.956** | **0.606** | **0.868** | **0.787** |
| Qwen3-Embedding-0.6B | MPS | 8 | 1024 | 596M | 0.670 | 0.556 | 0.822 | 0.889 | 0.558 | 0.806 | 0.726 |

bge-small gives identical rankings on CPU and MPS.

| Method | Device | Load s | Corpus s (2131 chunks) | Chunks/s | Words/s | Query ms (median) | Peak RSS MB | MPS driver MB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| bge-small-en-v1.5 | MPS | 2.0 | 24.5 | 87.1 | 10,381 | 14.6 | 422 | 1,065 |
| bge-small-en-v1.5 | CPU | 0.3 | 57.6 | 37.0 | 4,409 | 10.0 | 1,260 | - |
| embeddinggemma-2 | MPS | 5.1 | 348.7 | 6.1 | 728 | 46.7 | 1,229 | 5,353 |
| Qwen3-Embedding-0.6B | MPS | 14.6 | 789.7 | 2.7 | 322 | 97.5 | 609 | 2,227 |

On MPS the weights live in unified memory that RSS does not show. The *MPS driver* column (`torch.mps.driver_allocated_memory`, read after encoding) is the better indicator of pressure on the 8 GB machine.

Strict MRR@10 by work:

| Method | Theogony (13) | Library (22) | Epitome (10) |
|---|---:|---:|---:|
| BM25 | 0.564 | 0.505 | 0.567 |
| bge-small-en-v1.5 | 0.385 | 0.540 | 0.476 |
| embeddinggemma-2 | 0.620 | 0.791 | 0.803 |
| Qwen3-Embedding-0.6B | 0.626 | 0.631 | 0.813 |

### Token lengths and truncation

The official corpus was counted with each model's own tokenizer (raw chunk text, special tokens included):

| Model | Max input | Median tokens | p99 | Max | Truncated chunks |
|---|---:|---:|---:|---:|---:|
| bge-small-en-v1.5 | 512 | 195 | 340 | 556 | 1 |
| embeddinggemma-2 | no limit set in its config | 193 | 349 | 544 | 0 |
| Qwen3-Embedding-0.6B | 32,768 | 200 | 364 | 565 | 0 |

The `max_words=160` budget gives about 200 tokens per chunk. The one chunk bge-small truncates is Epitome 7.27, a list of names (152 words, 556 tokens). EmbeddingGemma's config sets no real limit (`max_seq_length` is a huge placeholder). That is safe here because the longest chunk is 544 tokens, but Task 4.2 should set an explicit maximum.

## 4. How sure we are

Paired bootstrap of the MRR@10 difference, EmbeddingGemma minus each other method:

| Comparison | Mean difference | 95% CI |
|---|---:|---|
| vs BM25 | +0.209 | 0.094 to 0.328 |
| vs bge-small (MPS or CPU) | +0.263 | 0.136 to 0.393 |
| vs Qwen3-0.6B | +0.074 | -0.024 to 0.178 |

EmbeddingGemma is clearly better than BM25 and bge-small. Against Qwen3 the interval includes zero, so the choice between those two rests on speed, query latency and memory, not on quality.

## 5. Error notes

- All three dense models miss q27 ("Who shaped the first humans out of water and earth?"). Library 1.7.1 is one short sentence inside a larger chunk, and BM25 finds it at rank 3 through the words *water* and *earth*.
- q34 (Sisyphus, asked only as "the founder of Corinth") fails for every method except Qwen3 at rank 10. Questions that need a two-step link (founder of Corinth -> Sisyphus -> punishment) are a target for graph retrieval in Phase 7.
- BM25 wins when the question repeats a rare source word, and fails when the wording is paraphrased (q20 poisoned garment, q40 one-eyed giant, q26 great flood). Dense and lexical errors overlap little, so hybrid lexical + dense retrieval is worth testing in Phase 7.
- Counting attached notes as relevant raises MRR for every method. Notes repeat the story with references, so Phase 4 retrieval should decide whether to prefer body chunks.

## 6. Limitations

- 45 queries written and labelled by one annotator (the coding agent). The intervals above are wide, and a second annotator or a larger set would strengthen the decision. The query file is versioned (`query_set_version` 1.0) so it can be extended without breaking comparisons.
- A long Library section can become several chunks. Any chunk of a labelled passage counts as relevant, even if the answer sentence is in another chunk of that passage.
- Only models already in the local cache were tested, because the disk had about 3 GB free. Other small models (for example `all-MiniLM-L6-v2`, `e5-small-v2`) were not tried.
- The batch size is 32 for bge-small and 8 for the two larger models (32 runs out of memory). Batch size changes speed and memory, not rankings.
- MPS timings depend on what else is running on the laptop. They are a single run, not an average.

## 7. Reproduce

```bash
HF_HUB_OFFLINE=1 uv run python scripts/benchmark_embeddings.py --models bge-small-en-v1.5 --devices mps cpu
HF_HUB_OFFLINE=1 uv run python scripts/benchmark_embeddings.py --models embeddinggemma-2 qwen3-embedding-0.6b --batch-size 8
uv run python scripts/benchmark_embeddings.py --models   # rebuild the report from saved runs
```

Outputs (ignored by Git):

- `data/benchmarks/embedding_benchmark/runs/<model>__<device>.json`: one file per run, with per-query metrics and the environment.
- `data/benchmarks/embedding_benchmark/embedding_benchmark_report.json`: summary, BM25 baseline and bootstrap comparisons.

The `.gitignore` patterns `models/` and `embeddings/` are now anchored to the repository root (`/models/`, `/embeddings/`). Unanchored, they would have ignored `src/mythosgraph/embeddings/`.
