# Claim candidate validation

**Task:** 5.7 — validate type, relation, duplicates, and exact evidence spans

**Date:** 2026-11-01 (Europe/Brussels)

`src/mythosgraph/extraction/claim_validation.py` provides a fail-closed gate
for one passage's extracted candidates. It uses the Task 5.3 Draft 2020-12
JSON Schema, the Task 5.6 curated entity registry, and the exact canonical
Passage v1.0 text. It never produces an accepted graph claim. A candidate
with no mechanical issues has status `review_required`, because code cannot
establish that the words truly state the proposed relation and direction.

## Checks

1. The record must match `schemas/claim_extraction.schema.json`; unsupported
   predicates, endpoint types, missing fields, and extra fields fail.
2. `passage_id` must match a supplied canonical passage, whose own source ID
   and schema version must be consistent. The supplied passage-text SHA-256
   must match the exact UTF-8 text. The CLI first runs the full ingestion
   audit against `data/sources.json` and the six canonical outputs.
3. Each subject, object, evidence, and optional attribution span must be
   in bounds and satisfy `passage.text[start:end] == span.text`. Offsets are
   zero-based, end-exclusive Python string indices.
4. Both named endpoints must resolve through `data/entity_registry.json`.
   An unknown name, missing curated context, or model type hint that conflicts
   with the registry blocks the candidate. A `null` type is flagged for
   review. Self-relations are blocked.
5. A duplicate of the same resolved pair, predicate, passage, and attribution
   span is blocked. `SIBLING_OF` and `SPOUSE_OF` pairs are sorted by stable ID
   for this check, so reversing their textual order does not evade it.
   Distinct passages and distinct attribution spans remain separate claims.

Even after all these checks, a reviewer must assess whether the evidence
states the relationship, `PARENT_OF` has the correct direction, a local
pronoun is unambiguous, the attribution qualifies the right statement, and
the account is explicit rather than inferred. The validator signals this
with `semantic_evidence_review_required`; it never calls such a claim
`accepted`. Task 5.8 defines the reviewed assertion and account-link contract
in `docs/claim_provenance.md`; it does not retroactively accept pilot output.

## Offset suggestions are separate from validation

`propose_unique_span_repairs` does not mutate the model response. It proposes
new offsets when an exact quoted string occurs once in the passage. A repeated
name can also be placed when it occurs exactly once inside a uniquely placed
evidence quote. If neither condition holds, the field remains unresolved;
the function never picks the nearest occurrence to a model's bad offset.
Correctly locating a quote does **not** prove that it supports the proposed
relationship. Review is required before any suggested offset is used.

On the ten Task 5.5 outputs, all 25 original candidates were blocked. Exact
quote placement was possible for all spans of 21 candidates; four retained
ambiguous or absent placements. Rechecking only the 21 suggested copies left
14 blocked (largely unresolved registry names) and seven `review_required`.
Those seven are not accepted: the pilot's manual review already identified
unsupported direction and attribution errors among the model proposals.
The original ten raw outputs remain unchanged, and **zero claims enter the
graph** from this pilot.

Run the reproducible audit from the Phase 5 checkout, pointing to a checkout
with the local canonical corpus:

```bash
PYTHONPATH=src uv run --no-project --with jsonschema==4.26.0 \
  python scripts/validate_extraction_pilot.py \
  --corpus-root /path/to/mythosgraph
```

The report is written to ignored
`data/processed/extraction_validation_report.json`. It includes per-claim
blocking issues, review flags, unchanged model candidates' indices, and
separate offset suggestions. It contains no accepted-claim output.
