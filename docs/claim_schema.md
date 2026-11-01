# Passage claim extraction schema

**Task:** 5.3 — JSON schema for subject, predicate, object, passage, and evidence

**Schema:** `schemas/claim_extraction.schema.json` (Draft 2020-12, version `1.0`)

**Date:** 2026-11-01 (Europe/Brussels)

The schema describes **candidate claims from one canonical passage**. It is
the boundary between model output and validation, not a graph import format.
The relation vocabulary and directions are defined in
`docs/relation_types.md`; figure types are defined in `docs/entity_types.md`.
No candidate becomes an accepted claim merely by matching this JSON schema.

## Record shape

| Field | Requirement | Meaning |
|---|---|---|
| `schema_version` | required, `"1.0"` | Version of this candidate contract, separate from passage/chunk schema versions. |
| `passage_id` | required | Existing canonical `Passage.passage_id`. The source and work are resolved through the passage record and source manifest. |
| `passage_text_sha256` | required, lowercase SHA-256 | Hash of the exact UTF-8 encoded canonical `Passage.text`; guards against applying offsets to changed text. |
| `claims` | required array, may be empty | Explicit family-relation candidates found in that passage. An empty array is the correct output when no supported relation is stated. |

Each `claims[]` item has `subject`, `predicate`, `object`, `evidence`, and
`basis`. `predicate` is one of `PARENT_OF`, `SIBLING_OF`, or `SPOUSE_OF`;
`basis` is always `explicit`. `CHILD_OF` is an inverse query view, so it is
not allowed in candidate output. Inferred relationships have no representation
in this schema.

`subject` and `object` are **named mentions**, each with exact `text`,
`start`, `end`, and `entity_type`. The type is one of the five pilot figure
types, or `null` when unresolved. Their text is a surface form from this
passage, not a canonical entity name or an `entity_id`. Entity IDs and alias
resolution are Task 5.6; `null` candidates need review before acceptance.

`evidence` has exact `text`, `start`, and `end`. It should cover the words
stating the relationship, including a local pronoun if needed. An optional
`attribution` span records source wording that qualifies or attributes an
account (for example, “some say”). Task 5.8 retains that span in the reviewed
claim's provenance and requires manual confirmation of what it qualifies;
see `docs/claim_provenance.md`.
Negated, merely hypothetical, or unsupported relationships are omitted.

All offsets are **zero-based, end-exclusive Python `str` indices** into the
canonical passage's `text`, matching the chunk corpus offset convention. For
every span, `span.text` must equal `passage.text[span.start:span.end]`. Offsets
are not byte positions and are never relative to a chunk. The example at
`schemas/examples/library_1_9_1.json` contains two candidates from
`Library 1.9.1`: Athamas as Phrixus's parent and Athamas as Ino's spouse. Its
`entity_type` values are `null` because the example does not perform entity
resolution or type review.

## Validation boundary

The JSON Schema checks required fields, field types, controlled vocabularies,
nonblank span text, nonnegative offsets, SHA-256 syntax, and rejects unknown
fields. It cannot prove that an offset is in bounds, an `end` exceeds its
`start`, a text/hash matches the canonical passage, a name identifies the
correct figure, or that the evidence actually supports the direction and
predicate. Task 5.7 now makes the mechanical checks against the audited
passage corpus (see `docs/claim_validation.md`). A candidate that passes them
still requires semantic evidence review before acceptance. The passage ID
must resolve through the canonical records; a matching-looking prefix is
insufficient.

`passage_id` and `passage_text_sha256` are pipeline-owned provenance fields.
The extractor can propose `claims`, but the pipeline must bind them to the
passage being processed and recompute the hash. Model, prompt, and input
version metadata for cacheable intermediate storage belong to Task 5.9.
Accepted claim IDs are assigned only after evidence validation and entity
resolution; the model does not mint them.

For a reproducible schema check, validate both the schema itself and the
example with a Draft 2020-12 validator. Semantic checks remain a separate
gate.

**Follow-up after Task 5.8:** This v1 schema remains the pipeline candidate
contract. Future model output uses the quote-only v2 schema; code supplies
offsets and provenance before the v1 validator runs. See
`docs/quote_extraction_v2.md`.
