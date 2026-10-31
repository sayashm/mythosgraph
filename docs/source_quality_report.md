# MythosGraph — Source Quality Report

**Date:** 2026-10-30

**Phase:** 1 — Source Collection

**Task:** 1.4 — Quality Control

**Status:** Preliminary technical checks passed; content review pending

## 1. Overview

Six source files were checked for file integrity, readability, and basic technical quality.

| Format | Files | Initial result |
|---|---:|---|
| TXT | 1 | UTF-8 readable |
| XML | 3 | Successfully parsed |
| PDF | 2 | Extractable text available |

All six files passed SHA-256 verification against `data/sources.json`.

## 2. TXT Quality Check

**File:** `hesiod_collected_works_evelyn_white.txt`

- Encoding: UTF-8 readable using `utf-8-sig`
- Characters: 533,635
- Lines: 10,430
- Result: Passed

## 3. XML Quality Checks

The following files were successfully parsed using Python's `xml.etree.ElementTree`:

- `hesiod_theogony_evelyn_white_1914.xml`
- `pseudo_apollodorus_library_frazer_1921.xml`
- `pseudo_apollodorus_epitome_frazer_1921.xml`

**Result:** All three files passed basic XML syntax validation.

## 4. PDF Quality Checks

### Hesiod — Heumann (2021)

**File:** `hesiod_theogony_heumann_2021.pdf`

- Total pages: 53
- Pages with extractable text: 51
- Pages without extractable text: 2
- Pages without text: 2, 4
- Page 20: 1,615 extractable characters

**Result:** Text extraction is technically feasible.

### Pseudo-Apollodorus — Frazer (1921), Volume I

**File:** `pseudo_apollodorus_library_frazer_1921_vol1.pdf`

- Total pages: 472
- Pages with extractable text: 459
- Pages without extractable text: 13
- Pages without text: 2, 3, 6, 8, 9, 10, 64, 191, 358, 359, 468, 469, 470
- Page 20: 1,618 extractable characters

**Visual inspection:**

| PDF page | Observation |
|---|---|
| 64 | Blank page |
| 191 | Scanned heading: BOOK II |
| 358 | Blank page |
| 359 | Scanned heading: BOOK III |

**Result:** Text extraction is technically feasible. Book headings may require structural handling during ingestion.

## 5. Remaining Quality Checks

- [ ] Verify text completeness against source editions.
- [ ] Inspect extraction quality and possible OCR errors.
- [ ] Verify chapter, book, section, and page references.
- [ ] Review the remaining pages without extractable text.
- [ ] Compare overlapping PDF, XML, and TXT editions.

## 6. Conclusion

All six sources passed preliminary technical quality checks.

No immediate full-document OCR requirement has been identified.

**Task 1.4 remains partially complete until content completeness and structural references are verified.**


### XML Structure and Text Extraction

Tested source: Pseudo-Apollodorus, The Library (Frazer 1921)

- XML contains hierarchical book, chapter, and section divisions.
- Successfully located and extracted Library 1.1.1.
- Editorial notes are embedded inside the primary text.
- Using `itertext()` directly mixes primary text with editorial notes.
- Removing note elements without preserving their `tail` causes text loss.
- A recursive extraction function successfully excluded notes while preserving their tails.
- Initial extraction test passed for Library 1.1.1.

Status: PASS (single-section test)

Pending:
- Validate extraction across additional sections.
- Extract editorial notes separately.
- Verify citation structures in the other XML sources.

## XML Citation Structure Validation

### Pseudo-Apollodorus — The Library
- Citation hierarchy: Book → Chapter → Section.
- Example: Library 1.1.2.
- Section lookup tested successfully.
- Editorial notes must be excluded from narrative text.

### Hesiod — Theogony
- Citation structure uses numbered text segments.
- 216 `<l>` elements identified.
- Most markers follow increments of five.
- Special identifiers include 929a, 929e, 929j, 929o, and 929t.
- Line identifiers must be preserved as strings.
- Editorial notes must be separated from the primary text.
- Exact citation ranges require further validation.

### Pseudo-Apollodorus — Epitome
- Citation hierarchy: Chapter → Section.
- Example: Epitome 1.2.
- Section lookup tested successfully (287 characters).
- Editorial notes can be excluded during extraction.
- Text extraction has spacing issues, e.g. "territoryheld".
- Whitespace normalization needs improvement.

### Overall Assessment
- All three XML sources support structured citation lookup.
- Citation schemes differ between sources.
- Text extraction requires further cleaning and validation before ingestion.
