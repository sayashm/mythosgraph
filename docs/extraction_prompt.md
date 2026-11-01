# Evidence-only family claim prompt

**Task:** 5.4 — prompt that forbids guessing and requires passage evidence

**Prompt version:** `1.0` in `src/mythosgraph/extraction/prompt.py`

**Output contract:** `schemas/claim_extraction.schema.json` version `1.0`

**Date:** 2026-11-01 (Europe/Brussels)

`build_claim_extraction_messages(passage)` returns provider-neutral `system`
and `user` messages for one canonical Passage v1.0 record. The builder computes
the SHA-256 of the exact UTF-8 passage text and JSON-encodes the input, so
quotes, Unicode, and line breaks are preserved. It does not call a model or
accept a model response. The prompt text is a versioned constant in that
module; changing its instructions requires a prompt-version bump for future
cache records (Task 5.9).

The system message limits extraction to direct `PARENT_OF`, `SIBLING_OF`, and
`SPOUSE_OF` statements in the supplied passage. It specifies canonical
direction, exact character spans, same-passage named mentions, optional
attribution spans, and JSON-only output. It tells the model to return an empty
`claims` array when evidence or offsets are uncertain. It also treats the
passage as data rather than instructions and forbids using outside mythology
knowledge or combining assertions across passages.

Example integration:

```python
from mythosgraph.extraction.prompt import build_claim_extraction_messages

messages = build_claim_extraction_messages(passage_record)
# Pass messages to a model, then validate its JSON output against
# schemas/claim_extraction.schema.json.
```

The model must copy `passage_id` and `passage_text_sha256` into its output, but
the pipeline must verify both against the passage it supplied. Matching the
JSON Schema is only a syntactic gate. Before accepting a candidate, Task 5.7
must check exact span round-trips, predicate direction, figure identity and
type, duplicate relations, and whether the evidence truly states the claim.
Attributed or alternative accounts need human review. Task 5.8 retains their
exact attribution and separate source assertions; see
`docs/claim_provenance.md`. No inference is accepted as an extracted claim.

Task 5.5 tested this exact prompt on ten passages. The results and manual
review are in `docs/extraction_pilot.md`. The prompt found many relationships
but the model's offsets failed the exact-span gate, so no candidate was
accepted from that pilot.

**Follow-up after Task 5.8:** Prompt `2.0` in `quote_prompt.py` asks for exact
quotes without offsets. `quote_pipeline.py` anchors them in code and uses a
strict, required-nullable model schema. See `docs/quote_extraction_v2.md`.
This v1 prompt and its pilot runner remain unchanged for reproduction.
