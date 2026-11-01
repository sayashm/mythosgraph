# MythosGraph Chunking Comparison

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 3.2 - compare fixed-size, recursive, and section-aware chunking

**Chunk schema version:** 0.1 (experimental; finalized in Task 3.3)

**Verified locally:** 2026-10-31 (Europe/Brussels)

**Decision:** `section_aware` is selected for the next tasks.

> **Update after Task 3.3:** the numbers below are the Task 3.2 snapshot with chunk schema 0.1. Task 3.3 added PDF page continuation to `section_aware` (sentence-cut rate 0.212 -> 0.115), moved this comparison to `data/chunks/comparison/`, and renamed the runner to `scripts/compare_chunking.py`. The current numbers are in `docs/chunk_corpus.md`.

## 1. Input corpus and fixed settings

All three strategies ran on the same six inputs with the same settings. PDFs use the Task 3.1 cleaned view; the other sources use their canonical ingestion output. The runner first re-runs the Phase 2 audit and refuses a cleaned PDF whose hash differs from `pdf_cleaning_report.json`.

| Input | Passages | SHA-256 |
|---|---:|---|
| `data/processed/hesiod_evelyn_white_1914.json` | 119 | `c719adc646593fa2bf8a466da51962f6c760e305652bf81ef9d78111d4743537` |
| `data/processed/hesiod_theogony.json` | 248 | `fa174eeccd165cf8428afc0ec80ee6a724683303022c02acaee697af314243c3` |
| `data/processed/apollodorus_library.json` | 1033 | `bcc0b1680761e45f2f5de7033e22b10118d59a5507adbea29f3f80e084b19fad` |
| `data/processed/apollodorus_epitome.json` | 414 | `6fe5566c30e529cc4f615d89b8c6c4d3439372bddfee9cb83bf5aa36c5d8b26c` |
| `data/processed/cleaned/pseudo_apollodorus_library_frazer_1921_vol1_pdf.json` | 326 | `adcf1215bbb0ed05c7cad0187721647e28cfd7805f4f3d5bbc5ce8a0d4a725fa` |
| `data/processed/cleaned/hesiod_theogony_heumann_2021_pdf.json` | 48 | `19a2a5c9489ce59f2b6490b4267e6f3e2b44a9ca788c619b893ef07ded6c97eb` |

Settings (`ChunkingConfig`): `max_words=160` for every strategy and `overlap_words=32` (20%) for the fixed-size window only. A word is a `\S+` token. 160 words is roughly 200-220 subword tokens, below the 256-token limit of common small Sentence Transformers models; the embedding model itself is chosen in Task 4.1.

Chunks never cross a source. Output: `data/chunks/<strategy>/<source_id>.json` and `data/chunks/chunking_comparison_report.json` (both ignored by Git, reproducible with `uv run python scripts/chunk_corpus.py`).

## 2. Strategies

- **fixed_size:** a sliding 160-word window with 32-word overlap over the source's passages in file order. It ignores sentence, passage, and note boundaries. This is the naive baseline.
- **recursive:** splits each passage at blank-line blocks, then lines, then sentences, then words, only as far as needed to fit the budget, and then greedily merges the ordered pieces up to 160 words. Merging may cross passages, so it can join a note to body text.
- **section_aware:** splits passages into sentences and packs them only inside one structural group:
  - Library/Epitome body: the parent of the dotted section (`1.1.1` -> chapter `1.1`; `6.15a` -> `6`).
  - PDF body: the physical page.
  - Theogony XML / TXT body: the whole poem body (line markers carry no hierarchy).
  - Notes: notes that share a real parent passage (`<parent>:note:<n>`); a note without a parent passage, such as a TXT endnote or a PDF page-footnote block, is its own group.

  Body text and notes are never mixed. Sentences are partitioned by dynamic programming that minimizes the squared unused budget per chunk, which avoids short tail fragments. A sentence longer than 160 words falls back to word windows.

Sentence boundaries use a regex plus a list of classical citation abbreviations (`Hes.`, `Th.`, `Apollod.`, `Paus.`, `cf.`, ...) and single-letter initials. The same detector is used by both the recursive and the section-aware splitter and by the metrics, so the comparison stays fair even where the detector is imperfect.

## 3. Chunk record and citation invariant

Each chunk stores `chunk_id`, `strategy`, `source_id`, `document_id`, `source_type`, `language`, ordered `passage_ids`, `spans`, `references`, `sections`, `pages`, `word_count`, and `text`.

`spans` is a list of `{passage_id, start, end}` with Python character offsets into the parent passage's `text`. The invariant, enforced by `validate_chunks` for every chunk of every strategy:

```text
chunk.text == "\n\n".join(passage[span.passage_id].text[span.start:span.end] for span in chunk.spans)
```

The validator also checks unique chunk IDs, matching source/document/type/language, offsets in range, `word_count` within the budget, and that every word of every passage is covered by at least one chunk. `chunk_id` is `<first passage_id>:chunk:<strategy>:<start offset>`, so it stays stable when unrelated passages change.

## 4. Results

Corpus totals (2188 passages, 253,859 words). The passage baseline is the same sentence-cut metric applied to the unchunked passages: 0.247.

| Metric | fixed_size | recursive | section_aware |
|---|---:|---:|---:|
| Chunks | 1984 | 1924 | 2176 |
| Words min / p10 / median / p90 / max | 60 / 160 / 160 / 160 / 160 | 10 / 92 / 140 / 157 / 160 | 1 / 73 / 125 / 150 / 160 |
| Tiny chunks (< 20 words) | 0 | 3 | 67 |
| Redundancy (chunk words / passage words) | 1.249 | 1.0 | 1.0 |
| Chunks with a sentence cut (start or end) | 0.975 | 0.230 | **0.212** |
| Chunks mixing note and body text | 954 | 449 | **0** |
| Chunks crossing a structural group | 1063 | 488 | **0** |
| Chunks spanning more than one passage | 1404 | 771 | 691 |
| Duplicate chunk texts, corpus-wide | 0 | 1 | 5 |

Per source (chunks / sentence-cut rate / note-body mixed chunks):

| Source | Passages | Passage cut rate | fixed_size | recursive | section_aware |
|---|---:|---:|---|---|---|
| Evelyn-White TXT | 119 | 0.118 | 82 / 0.988 / 1 | 80 / 0.05 / 1 | 102 / 0.088 / 0 |
| Theogony XML | 248 | 0.815 | 82 / 1.0 / 37 | 75 / 0.88 / 26 | 97 / 0.443 / 0 |
| Library XML | 1033 | 0.006 | 892 / 0.967 / 411 | 842 / 0.006 / 202 | 901 / 0.007 / 0 |
| Epitome XML | 414 | 0.056 | 340 / 0.974 / 205 | 329 / 0.03 / 116 | 377 / 0.008 / 0 |
| Frazer PDF (cleaned) | 326 | 0.788 | 522 / 0.983 / 272 | 535 / 0.615 / 86 | 614 / 0.549 / 0 |
| Heumann PDF (cleaned) | 48 | 0.792 | 66 / 0.97 / 28 | 63 / 0.444 / 18 | 85 / 0.753 / 0 |

Two runs produced byte-identical chunk files and report (SHA-256 of the report: `e3855b1135819e67524befdcc4f8edf36cd10f234eefe4076d7991e135e4d57c`).

## 5. Manual sample review

The report stores deterministic samples per strategy and source (first, middle, last, and the first note-only, mixed note/body, and cross-group chunk). Observations from reviewing them:

- **fixed_size**, Library middle sample: it starts mid-sentence (`grown to man's estate, ...`) and ends inside Frazer's note on the Heraclid invasion, with no boundary in between. The first Library chunk joins Library 1.1.1 to the start of its long anthropological note. Retrieval would return mixed primary-text and commentary evidence.
- **recursive**, Heumann middle sample: clean sentence edges, but the body text `... Oceanus' fair-ankled` is followed directly by footnote `18 Pytho is the ancient name for Delphi ...`. The Library samples are clean at sentence level but still attach note 1 to body 1.1.1.
- **section_aware**, Library and Heumann samples: body chunks contain only primary text within one chapter or page; notes appear as separate chunks such as `18 Pytho is the ancient name for Delphi ...`.
- The 5 section-aware duplicates are cross-source only: identical Evelyn-White notes in the TXT and the Perseus XML, which are the same translation. No source has an internal duplicate.
- The tiny section-aware chunks are whole standalone notes (`i.e. Poseidon.`, `19 Pandora`, `Compare Hes. Th. 139ff.`), not fragments. Grouping notes by parent passage reduced them from 257 to 9 in the Library; the remaining ones have no sibling note to join.

## 6. Decision and trade-offs

`section_aware` is selected because it is the only strategy with zero note/body mixing and zero cross-group chunks. It also has the lowest sentence-cut rate and no redundancy, and every chunk round-trips to its passages and citations.

Accepted costs and open points:

1. **More and shorter chunks:** 2176 chunks vs 1924 (+13%), and 67 tiny note chunks. They are complete notes; Phase 4 can decide whether to embed notes separately or filter very short notes.
2. **PDF page breaks:** a PDF body chunk never crosses a page, so a sentence that continues on the next page stays cut (Heumann 0.753 vs recursive 0.444). This keeps each PDF citation on one page. Allowing a body chunk to continue onto the next retained page (with two spans) is the main candidate refinement for Task 3.3.
3. **Sentence detector:** regex-based; abbreviation coverage is limited to the list in `chunking.py`. Its errors affect all strategies equally.
4. **Theogony XML segments** end mid-sentence in the source (passage baseline 0.815); section-aware merging reduces this to 0.443 but cannot remove cuts where the passage stream itself is cut.

Embeddings and Qdrant remain out of scope.
