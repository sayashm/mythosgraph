# MythosGraph PDF Cleaning Policy

> **Update (Task 3.5, 2026-11-01):** the Frazer PDF footnote fix changed the corpus counts after this run (2756 passages, 2138 chunks; Frazer PDF cleaned view 388 passages). See `docs/pdf_footnote_fix.md` for the current figures.

**Task:** 3.1 - citation-safe text cleanup and content classification

**Policy version:** 1.0

**Verified locally:** 2026-10-31 (Europe/Brussels)

## 1. Scope and invariant

The Phase 2 ingestion outputs remain the complete, auditable page-level record. Task 3.1 writes a separate cleaned view under `data/processed/cleaned/`; it does not silently replace or delete ingestion passages.

Every retained record keeps its original `passage_id`, `source_id`, `document_id`, `reference`, and physical PDF `page`. Body passages receive `section="primary_text"`; attached footnote passages keep `section="footnotes"`.

Chunking, semantic correction of OCR errors, and embeddings are outside this task.

## 2. Text cleanup

The deterministic cleanup performs only these operations:

- Unicode NFKC normalization, including common ligatures such as `ﬁ` -> `fi`.
- Removal of soft hyphens.
- Joining an English word only when its hyphen is immediately followed by a real line break and a lowercase continuation.
- Whitespace normalization without joining unrelated text blocks.
- Removal of reviewed running-header/footer blocks such as `Theogony`, `APOLLODORUS`, `THE LIBRARY, ...`, and volume signatures.

It does not guess corrections for OCR substitutions such as `tuled` for `ruled`.

## 3. Reviewed page policy

### Hesiod / Heumann 2021

| Physical PDF pages | Classification | Action |
|---|---|---|
| 1-8 | title, license, contents, introduction, or blank | exclude |
| 9-38 | English primary text and its footnotes | retain |
| 39-50 | glossary | exclude |
| 51 | header/footer only | exclude |
| 52-53 | study questions | exclude |

Visual boundary checks confirmed page 8 as the end of the introduction, page 9 as the start of *Theogony*, page 38 as the end of the poem, page 39 as the start of the glossary, and page 52 as the start of the study questions.

### Pseudo-Apollodorus / Frazer 1921, Volume I

| Physical PDF pages | Classification | Action |
|---|---|---|
| 1-12 | scan/title/publication/contents/errata or blank | exclude |
| 13-47 | editorial introduction | exclude |
| 48 | scan noise | exclude |
| 49-63 | editorial summary and critical-note symbols | exclude |
| 64-65 | blank/title | exclude |
| odd pages 67-467 | English primary text and attached footnotes | retain |
| even pages 66-466 | Greek source text with unreliable OCR glyph mapping | exclude |
| 468-472 | blank, printer, library card, or cover | exclude |

Blank-page detection takes precedence over range rules. Page 190 is explicitly scan noise; page 191 is a non-extractable Book II divider. Visual checks confirmed the alternating Greek/English layout, the start boundary at pages 66-67, the Book II transition at pages 190-193, the final Greek/English pair at pages 466-467, and the library back matter at pages 471-472.

Footnotes on excluded Greek pages are excluded with their parent page so note linkage is not detached. This is a corpus-selection decision, not a claim that those scholarly notes lack value.

## 4. Verified output

| Source | Before | Retained body | Retained footnotes | After |
|---|---:|---:|---:|---:|
| Heumann PDF | 69 | 30 | 18 | 48 |
| Frazer PDF | 782 | 199 | 127 | 326 |
| **Total** | **851** | **229** | **145** | **374** |

The report `data/processed/pdf_cleaning_report.json` records all 525 page decisions, all 477 excluded passages with reasons, before/after samples, counts, and input/output SHA-256 hashes.

Deterministic output hashes after two consecutive runs:

```text
hesiod_theogony_heumann_2021_pdf.json
19a2a5c9489ce59f2b6490b4267e6f3e2b44a9ca788c619b893ef07ded6c97eb

pseudo_apollodorus_library_frazer_1921_vol1_pdf.json
adcf1215bbb0ed05c7cad0187721647e28cfd7805f4f3d5bbc5ce8a0d4a725fa

pdf_cleaning_report.json
ef0beea0acc6e385e44a36d3d2bb16f5289c0cc9217c2bae54c51c1d714ac4e7
```

## 5. Commands

```bash
uv run python scripts/ingest_pdf.py
uv run python scripts/clean_pdf.py
```

The cleaning runner refuses to proceed if the canonical PDF ingestion output is stale relative to a fresh extraction.

## 6. Known limitations

- English Frazer pages remain OCR text and contain spelling/substitution errors; Task 3.1 does not rewrite them heuristically.
- Footnote boundary detection remains heuristic. A short final page can retain its note in the body passage; the original page citation is still preserved.
- The policy is deliberately source-specific. A new PDF must receive a reviewed page policy and tests before entering the cleaned corpus.
- The glossary, study questions, editorial introduction, summaries, and Greek pages remain available in the complete ingestion output even though they are excluded from the cleaned retrieval view.
