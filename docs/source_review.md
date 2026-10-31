# MythosGraph — Source Review

## Purpose

This document records the provenance, bibliographic details, licensing evidence, selection decisions, and outstanding verification tasks for the six initial MythosGraph source files.

**Review updated:** 2026-10-30

**Project use:** Educational, research-oriented, noncommercial development.

**Scope:** Preliminary licensing assessment, **not** definitive legal clearance. Public redistribution of source files, substantial text excerpts, or derived datasets requires checking the applicable terms and attribution requirements.

## Review principles

- Ancient works and modern translations have separate copyright histories.
- An archive hosting a downloadable item does not, by itself, grant reuse rights.
- A digital edition may contain separately protected editorial material or other contributions.
- Record attribution, upstream links, modifications, and the license applicable to each source.
- Do not assume that a source's license automatically applies to MythosGraph's Python code.
- Keep raw source files out of the public Git repository until redistribution rights are confirmed.

---

## Source 001 — Hesiod: Theogony (Project Gutenberg TXT)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `hesiod_evelyn_white_1914` |
| Collection title | *Hesiod, the Homeric Hymns, and Homerica* |
| Target work | *Theogony* |
| Original author | Hesiod |
| Translator | Hugh G. Evelyn-White |
| Translation year | 1914 |
| Language | English |
| Digital source | Project Gutenberg |
| Gutenberg ID | 348 |
| Format | UTF-8 plain text |
| Local path | `data/raw/txt/hesiod_collected_works_evelyn_white.txt` |
| Source URL | https://www.gutenberg.org/ebooks/348 |

### Copyright and licensing assessment

**Reviewed:** 2026-10-29

Project Gutenberg identifies the ebook as public domain in the United States. Hugh G. Evelyn-White died in 1924; under the usual EU term of 70 years after the end of the author's year of death, the translation is expected to be in the public domain in Belgium/EU. This is a preliminary jurisdiction-specific assessment. Project Gutenberg's distribution terms and trademark rules remain relevant if redistributing its branded ebook.

**Decision:** Provisionally selected. **Legal status:** Provisionally approved; final verification pending.

**Processing note:** The downloaded collection includes works beyond *Theogony*. Identify and extract only the relevant section, preserving source provenance.

**Evidence:**
- https://www.gutenberg.org/ebooks/348
- https://www.gutenberg.org/policy/license.html
- https://www.wikidata.org/wiki/Q5931148

**Outstanding tasks:**
- [ ] Confirm copyright and redistribution status for the intended jurisdictions.
- [ ] Identify the exact boundaries of *Theogony* within the collection.
- [ ] Record SHA-256 and acquisition metadata.
- [ ] Register the source in `data/sources.json`.
- [ ] Validate extracted text against the original.

---

## Source 002 — Hesiod: Theogony (Perseus TEI XML)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `hesiod_theogony_perseus_xml` |
| Target work | *Theogony* |
| Original author | Hesiod |
| Translator | Hugh G. Evelyn-White |
| Translation year | 1914 |
| Digital publisher | Perseus Project / Trustees of Tufts University |
| Format | TEI XML |
| Local path | `data/raw/xml/hesiod_theogony_evelyn_white_1914.xml` |
| Repository | https://github.com/PerseusDL/canonical-greekLit |

### Copyright and licensing assessment

**Reviewed:** 2026-10-30

The inspected `teiHeader` identifies the Perseus Project but does **not** include an explicit `<licence>` or `<availability>` notice. The upstream repository README states that, **unless otherwise indicated**, its contents are licensed under **Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)**. The same README cautions that different Perseus components may have different copyright statuses.

**Working license:** CC BY-SA 4.0 under the repository-wide default, subject to item-specific exceptions and rights verification.

**Decision:** Provisionally selected for XML ingestion. Attribution and applicable ShareAlike obligations must be observed if licensed content or adaptations are shared.

**Evidence:**
- https://github.com/PerseusDL/canonical-greekLit
- https://creativecommons.org/licenses/by-sa/4.0/
- Inspected local XML `teiHeader` / `publicationStmt`.

**Outstanding tasks:**
- [ ] Record the exact upstream XML URL and repository commit.
- [ ] Verify that no file-specific exception supersedes the repository license.
- [ ] Record SHA-256 and acquisition metadata.
- [ ] Document attribution and transformations before redistribution.

---

## Source 003 — Pseudo-Apollodorus: Library (Perseus TEI XML)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `pseudo_apollodorus_library_frazer_1921_xml` |
| Target work | *Library* |
| Attributed author | Pseudo-Apollodorus |
| Translator | Sir James George Frazer |
| Translation year | 1921 |
| Digital publisher | Perseus Project / Trustees of Tufts University |
| Upstream XML filename | `tlg0548.tlg001.perseus-eng2.xml` |
| Format | TEI XML |
| Local path | `data/raw/xml/pseudo_apollodorus_library_frazer_1921.xml` |
| Repository | https://github.com/PerseusDL/canonical-greekLit |

### Copyright and licensing assessment

**Reviewed:** 2026-10-30

The inspected XML `publicationStmt` contains an explicit `<availability><licence>` declaration pointing to **CC BY-SA 4.0**. This is consistent with the upstream repository's default license.

**Working license:** CC BY-SA 4.0, explicitly identified in the XML header. Attribution is required when sharing licensed material; adaptations must satisfy the applicable ShareAlike requirements.

**Decision:** Selected for ingestion, with license-compliant use and redistribution.

**Evidence:**
- Local XML `teiHeader` / `publicationStmt` / `availability` / `licence`.
- https://github.com/PerseusDL/canonical-greekLit
- https://creativecommons.org/licenses/by-sa/4.0/

**Outstanding tasks:**
- [ ] Record the exact upstream XML URL and repository commit.
- [ ] Record SHA-256 and acquisition metadata.
- [ ] Prepare attribution and change notices for any published adaptations.

---

## Source 004 — Pseudo-Apollodorus: Epitome (Perseus TEI XML)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `pseudo_apollodorus_epitome_frazer_1921_xml` |
| Target work | *Epitome* |
| Attributed author | Pseudo-Apollodorus |
| Translator | Sir James George Frazer |
| Translation year | 1921 |
| Digital publisher | Perseus Project / Trustees of Tufts University |
| Upstream XML filename | `tlg0548.tlg002.perseus-eng2.xml` |
| Format | TEI XML |
| Local path | `data/raw/xml/pseudo_apollodorus_epitome_frazer_1921.xml` |
| Repository | https://github.com/PerseusDL/canonical-greekLit |

### Copyright and licensing assessment

**Reviewed:** 2026-10-30

The inspected XML `publicationStmt` contains an explicit `<availability><licence>` declaration pointing to **CC BY-SA 4.0**. This is consistent with the upstream repository's default license.

**Working license:** CC BY-SA 4.0, explicitly identified in the XML header.

**Decision:** Selected for ingestion, with license-compliant use and redistribution.

**Evidence:**
- Local XML `teiHeader` / `publicationStmt` / `availability` / `licence`.
- https://github.com/PerseusDL/canonical-greekLit
- https://creativecommons.org/licenses/by-sa/4.0/

**Outstanding tasks:**
- [ ] Record the exact upstream XML URL and repository commit.
- [ ] Record SHA-256 and acquisition metadata.
- [ ] Prepare attribution and change notices for any published adaptations.

---

## Source 005 — Pseudo-Apollodorus: Library, Volume I (scanned PDF)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `pseudo_apollodorus_library_frazer_1921_vol1_pdf` |
| Target work | *The Library*, Volume I |
| Attributed author | Pseudo-Apollodorus |
| Translator | Sir James George Frazer |
| Publication year | 1921 |
| Print publisher | William Heinemann, London (also G. P. Putnam's Sons, New York, on title page) |
| Digitized copy | University of Toronto, Robarts Library |
| Hosting platform | Internet Archive (linked from Open Library) |
| Internet Archive identifier | `librarywithengli01apoluoft` |
| Format | Scanned PDF; OCR exercise candidate |
| Local path | `data/raw/pdf/pseudo_apollodorus_library_frazer_1921_vol1.pdf` |
| Item URL | https://archive.org/details/librarywithengli01apoluoft |

### Copyright and licensing assessment

**Reviewed:** 2026-10-30

Frazer died in 1941. Under the usual EU copyright term of 70 years after the end of the author's year of death, the **1921 translation** is expected to be in the public domain in Belgium/EU (normally from 1 January 2012). The Internet Archive item page shown during review did **not** display an explicit reuse license. The availability of a scanned PDF is not itself proof of unrestricted redistribution rights. Check any additional protected editorial material and the terms relevant to the digital copy.

**Working assessment:** Translation likely public domain in Belgium/EU; rights and provenance of this particular digital file not fully verified.

**Decision:** Provisionally selected for local OCR development. Do not publicly redistribute the scanned PDF until the digital-copy assessment is complete.

**Evidence:**
- https://archive.org/details/librarywithengli01apoluoft
- Internet Archive item metadata reviewed: publication date 1921; publisher London Heinemann; volume 1; contributor Robarts – University of Toronto.

**Outstanding tasks:**
- [ ] Check digital-copy reuse terms and any added editorial material.
- [ ] Record the exact downloaded PDF URL and SHA-256.
- [ ] Confirm the PDF is image-only or determine which pages have extractable text.
- [ ] Validate OCR output against the Frazer XML while recording edition differences.

---

## Source 006 — Hesiod: Theogony (Michael Heumann PDF)

### Bibliographic information

| Field | Value |
|---|---|
| Source ID | `hesiod_theogony_heumann_2021_pdf` |
| Target work | *Hesiod's Theogony: A New Translation* |
| Original author | Hesiod |
| Translator | Michael Heumann |
| Publication date (archive metadata) | 2021-04-27 |
| Hosting platform | Internet Archive |
| Internet Archive identifier (as shown in item metadata) | `hesiods-theogony-translated-by-michael-heumann` |
| Format | PDF; text-layer status not yet independently tested |
| Local path | `data/raw/pdf/hesiod_theogony_heumann_2021.pdf` |
| Direct PDF URL | https://ia600508.us.archive.org/11/items/hesiods-theogony-translated-by-michael-heumann/Hesiod%27s%20Theogony%20-%20Translated%20by%20Michael%20Heumann.pdf |

### Copyright and licensing assessment

**Reviewed:** 2026-10-30

The Internet Archive item page displayed **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)** under “Usage.” This is a modern translation; it should **not** be treated as public domain merely because the ancient source text is old.

The archive metadata is evidence of the **license asserted on the item page**, but the review has not independently established that the rights holder authorized this license. Under the stated license, reuse requires attribution; licensed adaptations that are shared must meet ShareAlike terms; and use must be **noncommercial** unless separate permission or another legal basis applies.

**Working license:** CC BY-NC-SA 4.0 (as stated by the Internet Archive item; authority verification pending).

**Decision:** Provisionally selected for noncommercial educational/research use. Not approved for commercial use on the basis of this license.

**Evidence:**
- https://archive.org/details/hesiods-theogony-translated-by-michael-heumann
- https://creativecommons.org/licenses/by-nc-sa/4.0/
- Internet Archive item metadata reviewed: 2021-04-27 publication date; Usage: Attribution-NonCommercial-ShareAlike 4.0 International.

**Outstanding tasks:**
- [ ] Verify that the stated CC license was applied by the translator or another authorized rights holder.
- [ ] Record the exact downloaded PDF URL and SHA-256.
- [ ] Test whether the PDF contains extractable text or requires OCR.
- [ ] Document attribution and modifications for any released excerpts or adaptations.
- [ ] Reassess permissions before any commercial deployment.

---

## Source Review Status

| Source ID | Selection | Licensing / copyright assessment | File validation |
|---|---|---|---|
| `hesiod_evelyn_white_1914` | Provisional | Gutenberg: US public domain; EU translation status provisionally assessed | Pending |
| `hesiod_theogony_perseus_xml` | Provisional | CC BY-SA 4.0 repository default; item-level check pending | Pending |
| `pseudo_apollodorus_library_frazer_1921_xml` | Selected | CC BY-SA 4.0 expressly declared in XML | Pending |
| `pseudo_apollodorus_epitome_frazer_1921_xml` | Selected | CC BY-SA 4.0 expressly declared in XML | Pending |
| `pseudo_apollodorus_library_frazer_1921_vol1_pdf` | Provisional | Frazer translation likely EU public domain; digital copy review pending | Pending |
| `hesiod_theogony_heumann_2021_pdf` | Provisional | CC BY-NC-SA 4.0 asserted on archive item; rights-holder check pending | Pending |

## Publication and processing policy

1. **Local ingestion:** Keep all six source files in `data/raw/` while developing and testing, subject to the documented working assessments.
2. **Public Git repository:** Keep raw files and substantial extracted text excluded until each file's redistribution terms are checked. Publish code, schemas, test fixtures created by the project, and source metadata separately.
3. **Attribution:** For any shared licensed content, record creator/translator, Perseus or archive source as applicable, original URL, license URL, and whether changes were made.
4. **ShareAlike:** Evaluate whether a published transformation or dataset is an adaptation of CC BY-SA or CC BY-NC-SA material; apply the appropriate obligations to the affected material, not automatically to unrelated software code.
5. **Source integrity:** Capture SHA-256 checksums, upstream revision/download date, and parsing/OCR quality checks.
6. **Cross-source comparison:** The Evelyn-White TXT and XML represent the same translation, not independent corroborating testimony. Frazer's XML and PDF likewise overlap. Heumann's translation is distinct and subject to its noncommercial restriction.
7. **Before publication:** Revisit unresolved license-authority questions, digital-copy rights, attribution files, and the content of any public demo or generated dataset.

## Alternatives considered

| Version | Current decision | Reason |
|---|---|---|
| PDF hosted by Sufi Path of Love | Replaced | Edition/translation reuse rights not established; no longer the chosen PDF. |
| M. L. West translation | Not selected | Modern copyrighted translation; no suitable reuse permission established. |
