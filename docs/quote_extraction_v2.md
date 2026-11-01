# Quote-only extraction contract

**Follow-up:** Claude Code's Phase 5 review after Task 5.8

**Date:** 2026-11-01 (Europe/Brussels)

The Task 5.5 pilot used model-written character offsets. None of its 25
claims had every span correct. Future extraction uses
`schemas/claim_quotes_v2.schema.json` and prompt `2.0` instead: the model
returns exact quoted text for the named endpoints, relation evidence, and
optional attribution, with **no offsets, passage ID, hash, or entity IDs**.
The pipeline derives those from the supplied canonical passage. The original
Task 5.5 script, prompt, schema, saved responses, and metrics remain available
for historical reproduction.

## Two contracts

| Boundary | Contract |
|---|---|
| Model output | Quote schema `2.0`: `schema_version`, `claims[]`, named endpoint text and type hints, predicate, evidence quote, `basis = explicit`, and **required nullable** `attribution` quote |
| Validated candidate | Existing `schemas/claim_extraction.schema.json` version `1.0`: pipeline-owned passage ID and SHA-256, plus exact zero-based, end-exclusive spans |

`quote_prompt.py` gives the model the passage as JSON data and asks it to
copy exact substrings. `quote_pipeline.py` uses a strict Responses API
`json_schema` format (`strict: true`, `store: false`), then validates the
returned JSON locally. The schema marks every object property required and
sets `additionalProperties: false`; `attribution` is a string or `null`.
This follows the [official OpenAI Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses),
which describes required nullable fields and strict schema requirements.
The model can still return an unsupported relationship or a quote that is
absent from the passage; strict output shape does not establish truth.

## Deterministic anchoring

`anchor_quote_payload` first requires each evidence quote to occur exactly
once in the full passage. It then anchors each endpoint and non-null
attribution quote when it occurs once in the passage, or once inside that
evidence window. Missing, blank, or ambiguous quotes block that proposal
with its original index and reason. The function never uses the model's
guessed location or chooses a nearest match. It keeps only anchored proposals
in a separate v1 candidate record and retains rejected proposal indices in
`quote_issues`; it does not mutate the model output.

The derived v1 record still goes through Task 5.7 mechanical validation and
Task 5.8 human semantic review. A correct quote position does not prove
`PARENT_OF` direction, figure identity, explicit basis, or attribution scope.
No accepted graph claim is produced automatically.

## Offline check on the saved pilot

I stripped offsets from the ten saved Task 5.5 responses and re-ran anchoring
against the audited canonical passages, without a model call or changes to
the raw files:

| Outcome | Claims |
|---|---:|
| Original proposals | 25 |
| Quotes fully anchored | 21 |
| Missing or ambiguous quote | 4 |
| Anchored but blocked by Task 5.7 | 14 |
| Reached semantic review | 7 |
| Accepted or imported | 0 |

These counts match the Task 5.7 suggestion audit. They test deterministic
placement on previously generated quotes, **not** the quality or API behavior
of a new prompt run. The strict API call is covered by a fake-client test;
no new paid calls were made. Task 5.9 can use `request_quote_extraction` when
it adds versioned intermediate storage, retaining raw quote proposals,
anchoring issues, the derived candidate record, and later review separately.
