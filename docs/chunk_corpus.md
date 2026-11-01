# MythosGraph Chunk Corpus

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Tasks:** 3.3 - stable chunk output with citation metadata; 3.4 - chunk quality report and gate

**Chunk schema version:** 1.0

**Verified locally:** 2026-10-31 (Europe/Brussels)

## 1. What is produced

The official corpus uses the `section_aware` strategy selected in Task 3.2 (see `docs/chunking_comparison.md`), with `max_words=160`.

| File | Produced by | Content |
|---|---|---|
| `data/chunks/corpus/<source_id>.json` | `scripts/build_chunks.py` | official chunks, one file per source |
| `data/chunks/chunk_manifest.json` | `scripts/build_chunks.py` | schema, strategy, config, input/output SHA-256 and counts |
| `data/chunks/chunk_validation_report.json` | `scripts/validate_chunks.py` | Task 3.4 audit: metrics, gates and review samples per source |
| `data/chunks/comparison/...` | `scripts/compare_chunking.py` | Task 3.2 three-strategy comparison (not the official corpus) |

Everything under `data/chunks/` is ignored by Git and reproducible. Run order after ingestion and PDF cleaning:

```bash
uv run python scripts/build_chunks.py
uv run python scripts/validate_chunks.py
```

## 2. Chunk record, schema 1.0

| Field | Type | Meaning |
|---|---|---|
| `chunk_schema_version` | str | `"1.0"` |
| `chunk_id` | str | `<first passage_id>:chunk:<strategy>:<start offset>` |
| `strategy` | str | `section_aware` for the official corpus |
| `source_id`, `document_id`, `source_type`, `language` | str | copied from the parent passages, validated as equal |
| `content_kind` | str | `body`, `note`, or `mixed` (never `mixed` in the official corpus) |
| `passage_ids` | list[str] | parent passages in order |
| `spans` | list[{passage_id, start, end}] | character offsets (Python `str` indices) into each parent passage's `text` |
| `references`, `sections`, `pages` | list | distinct citation values of the parent passages, in order |
| `word_count` | int | `\S+` tokens in `text`, at most `max_words` |
| `text_sha256` | str | SHA-256 of the UTF-8 `text`; stable cache key for Phase 4 embeddings |
| `text` | str | `"\n\n".join(passage.text[start:end] for each span)` |

**Migration note (0.1 -> 1.0):** `content_kind` and `text_sha256` were added. The comparison outputs moved from `data/chunks/<strategy>/` to `data/chunks/comparison/<strategy>/`, and `scripts/chunk_corpus.py` was renamed to `scripts/compare_chunking.py`. Version 0.1 was never used downstream, so nothing has to be migrated; the 1.0 validator rejects 0.1 records.

## 3. Changes to section_aware in Task 3.3

**PDF page continuation (accepted).** A PDF body page continues the previous body page when the previous page does not end a sentence and this page starts in lowercase. Continued pages share one structural group. The tail sentence fragment of the first page and the head fragment of the next are glued, so no chunk boundary falls between them; the result is one chunk with two spans and two pages. If the glued pair would exceed the budget, the glue is dropped.

Effect on section_aware (same inputs, same budget):

| | Task 3.2 | Task 3.3 |
|---|---:|---:|
| Chunks | 2176 | 2131 |
| Sentence-cut rate, corpus | 0.212 | **0.115** |
| Heumann PDF cut rate | 0.753 | **0.154** |
| Frazer PDF cut rate | 0.549 | **0.300** |
| Mixed note/body chunks | 0 | 0 |
| Chunks crossing a structural group | 0 | 0 |

114 chunks now span two pages. Each span keeps its own `passage_id` and offsets, so the citation stays exact. Example: `PDF page 10 ... customs of all` + `PDF page 11 the immortals in the songs ...`.

**Short notes (decision: keep).** 67 chunks have fewer than 20 words. All are complete notes (`i.e. Poseidon.`, `19 Pandora`). They stay in the corpus as `content_kind="note"` chunks, because dropping them would lose evidence and merging them with body text would break the no-mixing rule. Phase 4 can embed notes separately or filter by `content_kind` and `word_count`.

## 4. Task 3.4 quality report and gate

`audit_chunk_corpus` (`src/mythosgraph/processing/chunk_pipeline.py`) does the following, and fails if any check fails:

1. Re-runs the Phase 2 ingestion audit and the cleaned-PDF staleness check.
2. Requires the manifest schema `1.0`, strategy `section_aware`, and coverage of all six canonical sources.
3. Compares input and output SHA-256 with the manifest (stale input or edited output fails).
4. Runs `validate_chunks` per source: text/span round-trip, offsets, metadata, `content_kind`, `text_sha256`, budget, unique IDs, and full word coverage of every passage. Chunk IDs must also be unique across sources.
5. Applies the gates per source: 0 mixed note/body chunks, 0 cross-group chunks, 0 within-source duplicate texts, redundancy exactly 1.0.

Results of the run on 2026-10-31 (2188 passages, 253,859 words):

| Source | Chunks | Body / note | Median words | < 20 words | Cut rate (passages -> chunks) | Two-page chunks |
|---|---:|---|---:|---:|---|---:|
| Evelyn-White TXT | 102 | 71 / 31 | 132 | 16 | 0.118 -> 0.088 | 0 |
| Theogony XML | 97 | 67 / 30 | 143 | 18 | 0.815 -> 0.443 | 0 |
| Library XML | 901 | 280 / 621 | 132 | 9 | 0.006 -> 0.007 | 0 |
| Epitome XML | 377 | 83 / 294 | 124 | 6 | 0.056 -> 0.008 | 0 |
| Frazer PDF (cleaned) | 576 | 414 / 162 | 120 | 9 | 0.788 -> 0.300 | 88 |
| Heumann PDF (cleaned) | 78 | 60 / 18 | 129 | 9 | 0.792 -> 0.154 | 26 |
| **Total** | **2131** | **975 / 1156** | **129** | **67** | **0.247 -> 0.115** | **114** |

All gates pass for all six sources. Corpus-wide there are 5 duplicate chunk texts; all are the same Evelyn-White notes in the TXT and the Perseus XML (the same translation), so they are not a within-source gate failure. Word count distribution: min 1, p10 76, median 129, p90 151, max 160.

The report holds deterministic review samples per source: first, middle, last, the first note-only chunk, and the first mixed or cross-group chunk, which does not exist in this corpus.

Two consecutive runs of the three chunk scripts produced byte-identical files. Hashes:

```text
chunk_manifest.json             957b77d3f12cfa9ee7e5dcc67a467b28ef65907aedadac187569384d1fb1cd4a
chunk_validation_report.json    f1b594aea11fa59e00e81ffc42c8b2e1deb1e20c80a577538300301111fff36a
comparison/chunking_comparison_report.json
                                090055c14f2ff1dad839ff88a93e7dced51f5d760f629bcfd22e861c5a088124
```

The manifest records the hash of every corpus file.

## 5. Known limitations

- The remaining sentence cuts are mostly source-side: Theogony XML segments that end mid-sentence (0.443), and Frazer OCR pages where a continuation starts with an uppercase name or a page block, which the lowercase-start rule cannot detect.
- The sentence detector is regex-based with a fixed abbreviation list in `chunking.py`.
- The Library and Epitome have more note chunks than body chunks (Frazer's commentary is long). Retrieval in Phase 4 should decide how notes are weighted against primary text.
- Embeddings and Qdrant are out of scope until Phase 4.
