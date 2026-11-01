# MythosGraph Citations

**Task:** 4.7 - citation to chunk, passage, page/section and source

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Result

Every `[C#]` an answer cites becomes a full citation that a person can check. It contains:

- the source, from `data/sources.json` (author, title, translator, year, format, URL, licence status);
- a readable reference;
- the chunk ID and content kind;
- every passage the chunk covers: passage ID, reference, section, page, character offsets, and the **exact quoted slice** of the passage.

Example from a live answer (`gpt-5.4-mini`, prompt `answer-v3`):

```
[C1] Pseudo-Apollodorus, The Library, Volume I (tr. Sir James George Frazer, 1921, pdf), PDF page 251 (printed page 187)
     chunk pseudo_apollodorus_library_frazer_1921_vol1_pdf:page:251:chunk:section_aware:0 (body)
[C2] Pseudo-Apollodorus, Library (tr. Sir James George Frazer, 1921, xml), Library 2.5.1
     chunk pseudo_apollodorus_library_frazer_1921_xml:2.5.1:chunk:section_aware:0 (body)
Offered but not cited: C3, C4, C5, C6
```

In the answer log (`data/answers/answer_log.jsonl`), each citation also stores its passages. For example, `hesiod_theogony_heumann_2021_pdf:page:22`, section `primary_text`, page 22, characters 705-1557, with the quoted text.

**Offline check over the whole corpus:** a citation was built for each of the 2131 chunks, and all 2131 resolved without errors (2188 passages loaded). `tests/test_citations.py` repeats this check.

## 2. How a citation is built and checked

`src/mythosgraph/generation/citations.py`:

1. `load_sources` reads the citation fields from the source manifest.
2. `load_passages` loads the passages of the cited sources from the inputs that were chunked. For the two PDFs that is the cleaned view, so offsets match.
3. `build_citation` resolves every span of the chunk to its passage and quotes `text[start:end]`. It reports a problem when:
   - a passage ID does not exist;
   - a passage belongs to another source;
   - the quoted slices, joined as the chunker joins them, do not rebuild the chunk text (SHA-256 against `text_sha256`);
   - the chunk text differs from the text shown to the model (the `text_sha256` saved in the answer's context);
   - the source is missing from the manifest.
4. `add_citations` adds the citations for the chunks an answer used, in label order. Any problems are added to the answer's `validation_errors`, so an answer with a broken citation is marked invalid.

`scripts/answer.py` prints the citations under the answer and lists the passages that were offered but not cited.

The reference shown comes from the chunk's passages. A chunk spanning more than two references is shown as a range (`Theogony line 155 - Theogony line 165`). PDF references carry both page numbers (`PDF page 251 (printed page 187)`).

## 3. What the citations already exposed

Being able to check citations turned up a second wrong-support error. For "What did Cronus do to his children?", the answer cites [C4], Theogony lines 155-165, for Cronus swallowing his children. Those lines describe *Uranus* hiding his children in the earth. The citation structure is valid, but the cited passage does not support the claim. The first such error (Task 4.6) was "stole fire" for Library 1.7.1. Both belong in the manual error log of Task 4.8. Checks of structure and text identity cannot judge meaning.

## 4. Known data issue: Frazer PDF footnotes labelled as body

> **Fixed in Task 3.5:** note-like body chunks fell from 116 to 14, and citations for all 2138 chunks still resolve. See `docs/pdf_footnote_fix.md`. The text below describes the issue as it was found.

In the Frazer Library PDF, about 116 of 414 **body** chunks look like Frazer's footnotes. The heuristic counted chunks with four or more classical-reference patterns such as `See`, `Schol.`, `Pausanias,`, `ii. 4`, `p. 387`; three of four random samples were plain footnotes, and the fourth was a note retelling another author. Heumann's PDF has none.

The cause is the Task 3.1 PDF cleaning: on many pages it did not split the footnote block from the body, so the notes stay inside the body passage (for example PDF page 293: the body passage ends with "See Athenaeus, xv. 11-13…").

Effects:

- these chunks compete with real body text in body-only search (`docs/semantic_search.md`) and take context slots;
- a citation to such a chunk is correct about where the text is, but labels it as body.

Fixing this needs better footnote detection in `pdf_cleaner`, then rebuilding chunks, embeddings and the Qdrant index. The embedding cache means only changed chunks are re-encoded. That is a task of its own and is not part of 4.7.

## 5. Schema note

Citations are a new part of the answer log record (`citations`). The answer log has no schema version yet, and nothing reads it apart from people; Task 4.8 should version it if it parses the log. Search results now also carry `text_sha256`, and so does each answer context entry.

## 6. Reproduce

```bash
docker compose up -d qdrant
HF_HUB_OFFLINE=1 uv run python scripts/answer.py "Who killed the Nemean lion and how?" --model gpt-5.4-mini
uv run pytest -q tests/test_citations.py
```
