# Claim provenance and conflicting accounts

**Task:** 5.8 — preserve source assertions and reviewed disagreements

**Date:** 2026-11-01 (Europe/Brussels)

`src/mythosgraph/extraction/provenance.py` defines an in-memory, source-scoped
review contract for explicit family claims. It does not import the Task 5.5
pilot or approve any of its model output. Task 5.9 will persist intermediate
records with model, prompt, and schema versions.

## Provenance carried by each assertion

`review_candidate` re-runs Task 5.7 mechanical validation for the selected
candidate. The caller must supply a passage and `Source` from an audited
canonical corpus. The function verifies their structural binding, then
copies the reviewed assertion into immutable value objects:

| Part | Retained fields |
|---|---|
| Source and location | `source_id`, source file SHA-256 and URL, `document_id`, `passage_id`, reference, section, and page |
| Exact text | passage-text SHA-256; subject, object, evidence, and optional attribution text with zero-based, end-exclusive offsets |
| Relation | stable resolved endpoint IDs and curated types, canonical predicate and orientation, `basis = explicit` |
| Identity | `claim_id` is a SHA-256 of the canonical assertion content, including its source and evidence; reviewer metadata does not affect the ID |

`SIBLING_OF` and `SPOUSE_OF` endpoint order is canonicalized with the mention
spans before hashing. `PARENT_OF` retains direction. A relationship repeated
in another source or passage receives another claim ID. The in-memory ledger
rejects a second assertion for the same pair, predicate, attribution, and
passage revision even if its evidence window differs. It does **not** dedupe
across sources or passages.

## Review states

Task 5.7 leaves mechanically valid candidates at `review_required`.
`review_candidate` accepts a human-supplied `ReviewDecision` of `accepted` or
`rejected`; it will not process a blocked candidate. Acceptance requires a
reviewer ID, timezone-aware timestamp, rationale, and five affirmative
attestations: the words support the relation, direction is correct, the basis
is explicit, both identities are confirmed, and any attribution applies to
the right statement. A rejection also retains its reviewer, time, and reason.
The application must authenticate the human reviewer; a string ID or boolean
attestation alone cannot prove who performed the review.

`ClaimLedger` retains each assertion and an append-only decision history.
Current status is the most recent decision. Identical decisions are
idempotent, and a changed decision must have a later timestamp. Accepted
claims are exposed separately from rejected claims. Rejection after an
earlier acceptance does not erase the assertion, prior review, or account
links, but removes it from the current accepted view.

## Divergent accounts

Two source assertions can coexist even when they give incompatible answers.
A reviewer may add an `alternative_account` or `contradicts` link between two
currently accepted claims, with reviewer, time, and rationale. Links are
unordered and cannot point to an unaccepted or missing claim. They are not
inferred from graph shape: two `PARENT_OF` assertions for one child may simply
name two parents, and two marriage claims need not conflict. Account links
remain in history if a claim is later rejected; the active-link view excludes
them until both endpoints are accepted again. Queries should show each
assertion with its own citation and any reviewed disagreement, rather than
selecting one universal genealogy.

The tests use **synthetic passages** with different named fathers for
Heracles to exercise preservation and links. These are software fixtures,
not historical claims or additions to the project corpus. No real pilot
candidate received a human decision during Task 5.8; accepted pilot claims
remain at **zero**.

## Boundary for Task 5.9

The dataclasses can be serialized with `dataclasses.asdict`, but this task
does not write a claim store. Task 5.9 should save raw candidates, mechanical
checks, quote suggestions, review events, assertions, and account links as
distinct records. It should include model, prompt, schema, registry, and
corpus versions, and preserve source-scoped IDs and review history on reload.
