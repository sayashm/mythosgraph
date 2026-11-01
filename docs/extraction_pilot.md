# Task 5.5: ten-passage extraction pilot

**Run and manual review:** 2026-11-01 (Europe/Brussels)

**Status:** pilot completed; no model candidate accepted as a validated claim

## Method

The fixed ten-passage set and 22 expected relations were written in
`data/eval/extraction_pilot_v1.json` **before** any model call. The selection
uses body passages from the three TEI sources and deliberately includes direct
relations, Heracles/Hercules spelling, an attributed account, rearing versus
parenthood, an unnamed antecedent, two different Cerberus mentions, and empty
cases. The canonical ingestion audit passed, and the runner checked every
selected passage's SHA-256 against the manifest. This is one annotator's
baseline; a second review is still needed for a stronger quality estimate.

`scripts/run_extraction_pilot.py` sent exactly these ten passages to
`gpt-6-luna` through the OpenAI Responses API, with prompt version `1.0`,
`reasoning.effort = none`, `max_output_tokens = 4000`, and `store = false`.
The run used JSON mode followed by local Draft 2020-12 schema validation.
OpenAI's strict structured-output format requires every object field to be
required, whereas this project's schema has an optional `attribution` span;
using JSON mode kept the Task 5.3 contract unchanged for the pilot.
The [OpenAI Docs model page](https://developers.openai.com/api/docs/models/gpt-6-luna)
lists this model and its Responses support; the
[structured-output guide](https://developers.openai.com/api/docs/guides/structured-outputs)
documents the strict-schema rule and JSON mode's weaker guarantee.

The raw model responses, API response IDs, token use, timing, and mechanical
issues are local-only under `data/processed/extraction_pilot_v1/` (ignored by
Git). `data/eval/extraction_pilot_review_v1.json` records the manual verdict
for every candidate and missed gold relation. `scripts/summarize_extraction_pilot.py`
reconciles the two tracked files with all ten local raw results.

## Results

| Passage | Gold | Model | Semantic matches | Manual finding |
|---|---:|---:|---:|---|
| Theogony 950 | 4 | 4 | 3 | Reversed `PARENT_OF` for Alcmena and Heracles. |
| Library 2.7.5 | 3 | 3 | 3 | Attached “according to Pherecydes” to parentage, though it qualifies the horn. |
| Library 1.3.5 | 2 | 3 | 2 | Invented `PARENT_OF(Hera, Hercules)` from an unrelated storm sentence. |
| Library 1.1.6 | 3 | 3 | 3 | Found the birth and two daughter relations; did not treat nursing as parenthood. |
| Library 1.9.8 | 5 | 8 | 5 | Added Poseidon as father of the twins and derived their sibling relation under the strict direct-statement rule. |
| Library 1.1.1 | 4 | 4 | 4 | Found the stated marriage and Sky's three named children. |
| Epitome 6.28 | 1 | 0 | 0 | Missed the stated Electra–Pylades marriage. |
| Epitome 7.28 | 0 | 0 | 0 | Correctly abstained on the Cerberus name list. |
| Theogony 310 | 0 | 0 | 0 | Correctly abstained with an unnamed mother and Hera's nursing. |
| Theogony 1 | 0 | 0 | 0 | Correctly abstained with Cronos's unnamed son. |
| **Total** | **22** | **25** | **20** | **5 unsupported proposals; 2 misses.** |

The semantic relation precision is **20/25 = 0.800** and recall is
**20/22 = 0.909** against these hand labels. These are pilot figures, not a
population estimate. In Library 1.9.8, Poseidon's paternity is contextually
plausible and “twin sons” may imply brotherhood; the strict pilot contract
requires the relation to be directly stated for the named endpoints. A second
annotator should adjudicate these borderline decisions.

All ten outputs were JSON objects that passed the Task 5.3 schema, but only
**7 of 77 individual spans** exactly matched the canonical passage at the
reported offsets. There were 70 span errors and **0 of 25 claims** had all
their required spans correct. The model often copied the right words while
miscounting character positions. Because exact evidence spans are mandatory,
**zero candidates pass the mechanical evidence gate**. The semantic matches
above were assessed by reading their quoted words in the source passage; they
are not accepted graph claims. One attributed claim was captured semantically
(Homer on Hephaestus), but its offsets also failed; one unrelated attribution
was attached to another claim.

The ten calls used **8,452 input tokens** and **2,852 output tokens**.
Total measured request latency was **32.93 seconds** (median 3.30 seconds per
passage). Estimated token cost was **$0.0022712** at the model's documented
standard rates of $0.10 input and $0.50 output per million tokens on the run
date. This is an estimate from reported tokens and does not reflect a billing
statement or cached-input discounts.

## Reproduction and next gate

On a checkout with the six canonical local sources and an `OPENAI_API_KEY` in
the corpus root's `.env`, run:

```bash
PYTHONPATH=src uv run --no-project --with openai==3.42.0 \
  --with jsonschema==4.26.0 --with python-dotenv==1.2.4 \
  python scripts/run_extraction_pilot.py --corpus-root /path/to/mythosgraph

PYTHONPATH=src python scripts/summarize_extraction_pilot.py \
  --corpus-root /path/to/mythosgraph
```

The first command resumes from matching saved results; `--force` makes new
paid calls. The raw-result aggregate SHA-256 for this run, hashing sorted
filename/null/file bytes, is
`23b375176bff04e19b4fa04daa32ab86f822d247a7c661a5ac694a95fa740868`.
The tracked pilot manifest SHA-256 is
`d6306efb74d120f9ba3554d1e1ff7925eeb7f45818efdebaeee58046ed5968a4`.

Task 5.7 now checks source hashes, exact quoted spans, entity identities and
types, and same-passage duplicates. Its separate offset suggestions can place
21 of 25 pilot claims' quotes, but only seven suggested copies pass the
mechanical gate; all seven still require semantic review. See
`docs/claim_validation.md` for the audit and reproducible command. The pilot
outputs have not been imported into Neo4j.

**Follow-up after Task 5.8:** The future extraction path uses exact quotes and
code-derived offsets with a strict model schema. The saved pilot and its
reproduction commands above remain v1. See `docs/quote_extraction_v2.md` for
the offline check on these same saved quotes.
