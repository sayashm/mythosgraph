# MythosGraph Frazer PDF Footnote Fix

**Task:** 3.5 - separate Frazer's footnotes from the body text in the Library PDF (follow-up to Task 3.1, found in Task 4.7)

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Problem

Task 4.7 found that about 116 of the 414 **body** chunks of the Frazer Library PDF (`pseudo_apollodorus_library_frazer_1921_vol1_pdf`) were really Frazer's footnotes. On page 293, for example, the body passage ended with "See Athenaeus, xv. 11-13…". These chunks competed with story text in body-only search and took context slots in answers.

Frazer's scan has no rule line above the notes, so the ingestor falls back to font size. Notes are about 7.0-7.25 pt and the English body about 8.25-8.5 pt (the Greek facing pages, about 9.3 pt, are excluded later by the cleaning policy). The old fallback missed most notes for two reasons:

- It only accepted footnotes below 45% of the page height. On short pages Frazer's notes start much higher: 29% on page 293, 41% on page 117.
- It estimated the body size as the average over blocks in the top half of the page. When a large note block sits there, the estimate falls to about 7.3 pt and no block looks smaller.

## 2. Fix

`_font_based_footnote_boundary` in `src/mythosgraph/ingestion/pdf_ingestor.py`:

- **Body size** = the largest font size among paragraph-sized blocks (at least 50 characters) below the running header. Blocks of at least 20 characters are used only when a page has no paragraph-sized block. This keeps a short, large heading from setting the body size, as on Heumann's "Study Questions" page.
- **Footnote boundary** = the top of the first block that comes **after the first body-size block** and has a font size of at most 0.87 times the body size (at least 10 characters). There is no fixed vertical floor any more.
- The rule-line detection used first (Heumann) is unchanged.

Two regression tests in `tests/test_pdf_ingestor.py`: a short body with notes starting high on the page (fails on the old code), and a large heading above normal text, which must stay body.

## 3. Result

The Heumann PDF is **unchanged**: identical ingestion and cleaned outputs (SHA-256 `93f4a518…` and `19a2a5c9…`). Only the Frazer PDF changed:

| Frazer Library PDF | Before | After |
|---|---:|---:|
| Pages where the footnote boundary changed | - | 144 (the even ones are Greek and excluded by cleaning) |
| Ingested passages | 782 | 873 |
| Cleaned passages (body / footnotes) | 374 (229 / 145) | 388 (199 / 189) |
| Chunks (body / note) | 576 (414 / 162) | 583 (280 / 303) |
| **Body chunks that look like notes** (4+ classical-reference patterns) | **116** | **14** |

The corpus as a whole:

| | Before | After |
|---|---:|---:|
| Ingestion passages (all six sources) | 2665 | 2756 (PDF 851 -> 942; footnote passages 1466 -> 1557) |
| Chunk corpus | 2131 chunks, manifest `957b77d3…` | 2138 chunks, manifest `00a12588…` |
| Sentence-cut rate | 0.115 | 0.137 (Frazer PDF 0.300 -> 0.376) |
| Unique chunk texts | 2126 | 2133 |
| Embedding vectors | `40955b80…` | `dc5656d8…` |

**Checking the split:**

- On six sample pages (29, 81, 95, 117, 293, 437), the body now ends with the story text and the notes begin where Frazer's notes begin.
- The 7 note chunks that look like narrative (no reference patterns, more than 60 words) are all genuine Frazer notes (a St. Elias festival, the legend of the exposed twins, Hyginus's version of Cadmus). No story text was found moved into notes.

The sentence-cut rate rose because many note blocks continue a note from the previous page and so start mid-sentence. That is a property of the notes, not a cut made by the chunker.

**What remains (14 note-like body chunks):**

- 5 come from pages that hold nothing but notes in small print (for example PDF pages 289, 291, 343). With no body-size text on the page, nothing counts as "smaller than body".
- About 9 are chunks where real story text is followed by notes whose OCR font size is not clearly smaller.

They are recorded here rather than handled with more source-specific rules.

## 4. Rebuild and checks

Everything after ingestion was rebuilt with the existing scripts, and every audit passed:

1. `scripts/ingest_pdf.py`, `scripts/validate_ingestion.py` (6 sources, 2756 passages) and `scripts/review_ingestion_samples.py`
2. `scripts/clean_pdf.py`
3. `scripts/build_chunks.py` and `scripts/validate_chunks.py` (2138 chunks; mixed note/body 0, cross-group 0)
4. `scripts/build_embeddings.py`: the cache re-encoded only the **262** changed texts (46 s instead of about 6 minutes); `scripts/validate_embeddings.py` passed
5. `scripts/index_qdrant.py` (server and `--local`): 2138 points, **213 stale points deleted**; `scripts/validate_qdrant_index.py` passed

The 45-question search evaluation is unchanged (MRR@10 0.738, body only 0.782, and Qdrant again equals numpy on 45 of 45). That is expected, because it scores only the three TEI sources. The change shows in full-corpus answers: the "See Athenaeus" note no longer appears among the six passages for "Why was Prometheus punished?". Citations for all 2138 chunks still resolve without errors (`tests/test_citations.py`).

`tests/test_ingestion_validation.py` pins the real corpus counts. They were updated to 2756 passages, 1557 footnote passages and 942 PDF passages.

## 5. Docs that describe the old corpus

`docs/pdf_cleaning_policy.md`, `docs/chunk_corpus.md`, `docs/chunking_comparison.md`, `docs/ingestion_error_matrix.md`, `docs/embedding_benchmark.md`, `docs/embedding_corpus.md`, `docs/qdrant_collection.md` and `docs/qdrant_index.md` record the run of their own task. Each now has a note pointing here for the current counts.

The Task 4.1 benchmark and the 4.5 evaluation score only the TEI sources, so their results still hold.
