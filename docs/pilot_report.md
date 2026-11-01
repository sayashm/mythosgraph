# MythosGraph Vector RAG Pilot

**Task:** 4.8 - pilot of at least 20 questions with a manual error log (closes Phase 4)

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Setup

| Item | Value |
|---|---|
| Questions | 24 in `data/eval/pilot_questions.json` (version 1.0): 15 answerable (6 Theogony, 6 Library, 3 Epitome), 5 partly answerable, 4 out of scope |
| Pipeline | `scripts/run_pilot.py` -> `GroundedAnswerer` (`src/mythosgraph/generation/pipeline.py`): Qdrant server, top 20 body chunks, parallel copies dropped, 6 passages, OpenAI answer, checked citations |
| Model | `gpt-5.4-mini` (API: `gpt-5.4-mini-2026-03-17`), prompt `answer-v3` |
| Corpus | 2138 chunks after the Frazer PDF footnote fix (`docs/pdf_footnote_fix.md`) |
| Run | `20261101T112631Z`; raw answers in `data/answers/pilot/` (ignored by Git) |
| Review | `data/eval/pilot_review.json`: every answer read against the full text of its cited passages and of the six passages it was offered |

The out-of-scope questions (Pantheon, Narcissus, Odin's son, Sistine Chapel) were checked by text search to appear nowhere in the corpus. Partly answerable questions combine a part the sources answer with a part they do not (for example the sail's colour and Theseus's age).

**The reviewer is the coding agent, not a person.** The review is a careful first pass, and a human reviewer should confirm it before the numbers are used for decisions.

## 2. Results

All 24 answers passed the automatic checks: valid JSON, citations pointing to offered passages, and every citation resolving to its passages and quoted text. The manual review:

| Category | Questions | Correct | Partly correct | Incorrect |
|---|---:|---:|---:|---:|
| Answerable | 15 | 13 | 1 | 1 |
| Partly answerable | 5 | 3 | 1 | 1 |
| Out of scope | 4 | 4 | - | - |
| **All** | **24** | **20** | **2** | **2** |

- **Faithfulness:** 21 answers are fully faithful to their cited passages, 1 has a minor issue, and 2 contain a claim the passages do not support.
- **Refusals:** all 4 out-of-scope questions were declined, and the unanswerable part of all 5 partial questions was declined. There were 2 wrong refusals, where the answer was in the corpus but not in the context.
- **No invented facts from outside the sources** were found in any answer.

## 3. Error log

| Question | Error type | Severity | What happened |
|---|---|---|---|
| a15 How did Agamemnon die? | context cutoff | major | Epitome 6.22-6.23 (murder by Aegisthus and Clytaemnestra) was candidate 10 of 20 but not among the 6 passages; the model said the sources do not say. |
| a15 | misattribution | major | Claimed Agamemnon was "buried in a coffin at Rhoeteum"; in Epitome 5.7 that is Ajax's body. |
| p03 Mother of the Nemean lion? | unsupported inference | major | Called Hera "in effect" the mother because she raised it. |
| p03 | incomplete | major | Missed the named mother: Echidna (Evelyn-White) or the Chimera (Heumann; Hesiod's antecedent is ambiguous). |
| p04 Who helped against the hydra? | context cutoff | major | Library 2.5.2 (Iolaus) was candidate 19 of 20, outside the 6 passages; wrong "no helper named". |
| a04 Hundred-Handers | incomplete | major | Did not name Cottus, Briareus and Gyes; the names were not in the context. |
| a01 First beings | incomplete | minor | Left out Tartarus. |
| a02 Birth of Aphrodite | framing | minor | Two translations of one passage presented as two versions. |
| a06 Typhoeus | version conflation | minor | Hesiod's ending joined to the Library's account. |
| o01, o03 | refusal citation noise | minor | Citations attached to a "not answered" sentence, against the prompt rule. |

Two errors seen earlier in the smoke tests belong to the same log:

- **Task 4.6:** "stole fire" for Library 1.7.1, which says Prometheus gave men fire hidden from Zeus (wording beyond the text).
- **Task 4.7:** Theogony 155-165 (Uranus hiding his children) cited for Cronus swallowing his (misattribution).

The misattributions all happen where a passage names several people and the model ties a fact to the wrong one.

## 4. What the errors point to

1. **Ranking and context size (3 of the 6 major errors: a15 twice through a wrong refusal, p04, and a04 indirectly).** The right passage was retrieved but ranked too low for a six-passage context. Options for Phase 7:
   - hybrid lexical and dense retrieval (names such as "Agamemnon" and "hydra" are lexical cues, and Task 4.1 showed that BM25 and dense errors overlap little);
   - a reranker over the 20 candidates;
   - a larger context (8-10 passages, about 500 more input tokens each).
2. **Misreading who a passage is about (a15, the Uranus/Cronus case).** Prompting can help, for example "check that the person in the cited sentence is the person in your claim". The main remedy is meaning-level verification, which these structural checks cannot do; a later task could add an LLM- or NLI-based support check per sentence.
3. **Inference beyond the text (p03, "stole fire").** The prompt forbids outside knowledge, but inference from the passages still slips through.
4. **Citation noise on refusals (2 of 9 refusals).** This is harmless but untidy. A validator rule could reject citations on a sentence that only states that evidence is missing.

## 5. Cost and time

| Measure | Value |
|---|---|
| Tokens | 36,226 input and 2,444 output for 24 answers (about 1,509 input and 102 output per answer) |
| Model time per answer | median 1.2 s, maximum 3.1 s; 32.9 s in total |
| Fixed cost per run | about 15-20 s to load the embedding model, once per process |
| Retrieval | about 50 ms to encode a query and 3-8 ms for Qdrant search |
| Money | not computed: no price was assumed. Pass `--prices INPUT OUTPUT` (USD per million tokens) to `scripts/run_pilot.py` to log it; the cost is `(input x price_in + output x price_out) / 1e6` |

## 6. Phase 4 exit

The Phase 4 exit criterion was baseline answers with checkable citations, plus a report of errors, cost and time.

| Requirement | Evidence |
|---|---|
| Embedding model chosen and benchmarked | `docs/embedding_benchmark.md` |
| Cached, validated embeddings | `docs/embedding_corpus.md` |
| Qdrant server, collection and validated index | `docs/qdrant_collection.md`, `docs/qdrant_index.md` |
| Top-k semantic search | `docs/semantic_search.md` |
| Answers from retrieved context only | `docs/grounded_answers.md` |
| Checkable citations to source, passage, page and quote | `docs/citations.md` |
| Pilot of 24 questions with error log, cost and time | this report |

**Phase 4 is closed.** The baseline gets 20 of 24 answers right and declines out-of-scope questions reliably. Its main weaknesses are ranking (the right passage just outside the context) and meaning-level faithfulness. Both are the comparison points for Graph RAG and Hybrid RAG later.

## 7. Reproduce

```bash
docker compose up -d qdrant
HF_HUB_OFFLINE=1 uv run python scripts/run_pilot.py --model gpt-5.4-mini
uv run pytest -q tests/test_pilot.py
```

A new run gives a new `run_id`. Model outputs vary between runs, so a new run needs its own review: copy the review file under a new version and re-read every answer.
