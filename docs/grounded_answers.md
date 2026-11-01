# MythosGraph Grounded Answers

**Task:** 4.6 - cloud LLM answer from retrieved context only

**Verified locally:** 2026-11-01 (Europe/Brussels)

## 1. Result

`scripts/answer.py` answers a question with an OpenAI model, using only passages retrieved from Qdrant. The answer cites them as `[C1]`, `[C2]`, and so on. On five sample questions, prompt `answer-v3` with `gpt-5.4-mini` (the API reports `gpt-5.4-mini-2026-03-17`) gave five valid answers:

- the three questions the sources answer were answered with correct citations;
- the partly answerable question was answered for the part the sources cover, and the gap was stated;
- the out-of-scope question was declined without citations.

| Question | Evidence | Answer (summary) | Cited | Input / output tokens | Time |
|---|---|---|---|---:|---:|
| Why was Prometheus punished? | yes | gave fire to humans without Zeus knowing; matched wits with Zeus; deceived him at Mecone | Library 1.7.1-2; Theogony 507-543 (Evelyn-White); Heumann p. 20 | 1518 / 95 | 1.6 s |
| Who killed the Nemean lion and how? | yes | Heracles: arrow failed, club, blocked one cave mouth, choked it | Frazer PDF p. 187; Library 2.5.1; Theogony 306-332 | 1537 / 130 | 1.7 s |
| What did Cronus do to his children, and how did Zeus escape? | yes | swallowed them at birth; Rhea hid Zeus in Crete and gave Cronus a stone | Heumann pp. 18-19; Theogony 453-491 (Evelyn-White) | 1473 / 113 | 1.9 s |
| What did Achilles say to Priam when Priam came to ransom Hector's body? | partly | sources do not give his words; they only say Priam ransomed the body and Hector was buried | Epitome 4.7 | 1547 / 78 | 1.7 s |
| Who built the Pantheon in Rome? | no | the provided sources do not answer it | none | 1442 / 44 | 1.5 s |

About 1.5k input and 100 output tokens per answer, and under 2 s per API call. Loading the embedding model adds about 15 s per script run. Cost is logged only when prices are given with `--prices`. No price was assumed here, so `cost_usd` is empty and the exact tokens are logged instead.

**One faithfulness slip found by reading:** the Prometheus answer says he "stole" fire. The cited passage (Library 1.7.1) says he gave men fire that he had hidden from Zeus. The answer is close, but the word is not in the cited text. The validator checks citation structure, not meaning, so errors like this are what the manual error log of Task 4.8 is for.

## 2. Pipeline

1. **Retrieve:** semantic search in Qdrant for the top 20 **body** chunks (Task 4.5 showed body-only retrieval is better).
2. **Select context** (`select_context`): walk the results in rank order and skip a chunk when more than half of its word 5-grams already occur in a selected chunk. This removes parallel copies of the same translation (Library TEI vs Frazer PDF, Theogony TEI vs Evelyn-White TXT) but keeps a different translation (Heumann) as separate evidence. Keep the first 6.
3. **Prompt** (`build_prompt`): each passage is labelled `[C#] <source_id> | <references>` followed by its text, then the question.
4. **Generate** (`OpenAIClient`): OpenAI Responses API with a strict JSON schema `{answer, insufficient_evidence, used_passages}` and `store=False`, so OpenAI does not keep the request.
5. **Validate** (`check_answer`): every `[C#]` cited in the text must exist, `used_passages` must equal the set cited in the text, and an answer that does not claim insufficient evidence must cite at least one passage. Output that is not valid schema JSON is kept as text and marked invalid. Invalid answers are logged with their errors, not dropped.
6. **Log** (`append_answer_log`): one JSON line per answer in `data/answers/answer_log.jsonl` (ignored by Git). Each line has the time, question, prompt version, model reported by the API, answer, validity and errors, used and offered chunk IDs with references and scores, token counts, seconds and cost.

## 3. Prompt versions

The instructions are in `src/mythosgraph/generation/answer.py` (`INSTRUCTIONS`, `PROMPT_VERSION`). They say: use only the passages and no outside knowledge; cite after each factual sentence; give each version if the passages disagree; say so if they do not answer.

| Version | Change | Why |
|---|---|---|
| answer-v1 | first version | the out-of-scope answer cited all six passages for "the sources do not answer" |
| answer-v2 | do not cite passages for a missing answer; cite only what they state | the partial answer improved, but the out-of-scope answer still listed six passages in `used_passages` without citing them; the validator marked it invalid |
| **answer-v3** | `used_passages` must equal the passages cited in the text, empty if none | all five answers valid |

All 13 calls are kept in the answer log (19,305 input and 1,162 output tokens in total).

## 4. Secrets and data

- The API key is read from the environment. `scripts/answer.py` loads the project's `.env` into its own process with `python-dotenv`. The key is never printed or logged, and `.env` stays ignored by Git.
- Only the question and the retrieved passages (public-domain translations from the corpus) are sent to OpenAI.

## 5. Known issues

- Some Frazer PDF notes are labelled as body text by the PDF cleaning (for example a note starting "See Athenaeus…" on PDF page 293 appeared in the Prometheus context). They take context slots but were not cited.
- Citations point to chunks and their references. Full citations to passage, page or section with span checks are Task 4.7.
- Five questions are a smoke test, not an evaluation. The 20-question pilot with a manual error log is Task 4.8.
- `--model` has no default. The model is the user's choice, and the API's own model version is logged.

## 6. Reproduce

```bash
docker compose up -d qdrant
HF_HUB_OFFLINE=1 uv run python scripts/answer.py "Why was Prometheus punished?" --dry-run   # context and prompt only
HF_HUB_OFFLINE=1 uv run python scripts/answer.py "Why was Prometheus punished?" --model gpt-5.4-mini
```

Tests (`tests/test_answer.py`) use a fake LLM and a fake OpenAI SDK, so they make no network calls.
