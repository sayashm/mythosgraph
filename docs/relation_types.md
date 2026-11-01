# Family relation types for knowledge extraction

**Task:** 5.2 — predicates, direction, and explicit/inferred boundary

**Status:** design contract for the family-relationship MVP

**Date:** 2026-11-01 (Europe/Brussels)

This document builds on the figure types in `docs/entity_types.md`. A relation
is an evidence-backed **claim made in a source**, not an unconditional fact
about mythology. Each accepted extracted claim must retain its canonical
`passage_id` and a span of text in that passage that supports the relation.
Conflicting claims remain separate.

## Canonical predicates

Only the following three predicates are stored as extracted family claims.
Both endpoints must resolve to individual figures in the Phase 5 pilot's
`Deity`, `Titan`, `Hero`, `MythologicalBeing`, or `Person` types. `Place`,
`Event`, `Work`, and `Passage` cannot be endpoints of these predicates.

| Predicate | Meaning and direction | Evidence example |
|---|---|---|
| `PARENT_OF` | `subject = parent`, `object = direct child`. Direction matters. A stated son/daughter relationship is normalized into this direction even when the child is named first. It does not assert an ancestor, guardian, nurse, or adoptive relationship. | `PARENT_OF(Athamas, Phrixus)` from `pseudo_apollodorus_library_frazer_1921_xml:1.9.1`, which says Athamas “begat a son Phrixus”. |
| `SIBLING_OF` | Two figures explicitly described as siblings. Symmetric in meaning; after entity resolution, store one unordered pair rather than two reverse claims. Full/half sibling status is unspecified unless a later qualifier records it. | `SIBLING_OF(Cretheus, Salmoneus)` from `pseudo_apollodorus_library_frazer_1921_xml:1.9.8`, which calls Cretheus “brother of Salmoneus”. |
| `SPOUSE_OF` | Two figures explicitly described as married or wedded. Symmetric in meaning; after entity resolution, store one unordered pair. It means the source reports a marriage, not that the marriage is current or exclusive. | `SPOUSE_OF(Athamas, Ino)` from `pseudo_apollodorus_library_frazer_1921_xml:1.9.1`, which says “he married a second wife, Ino”; “he” refers to Athamas in that passage. |

For symmetric predicates, a normalized pair is ordered by stable entity ID
only as a storage/deduplication convention. The order is not a semantic
direction. Before Task 5.6 resolves identities, preserve the names and their
textual order; do not invent stable IDs from a spelling alone. A figure cannot
be its own parent, sibling, or spouse in the accepted MVP claim set.

### `CHILD_OF` in the MVP scope

`docs/mvp_scope.md` lists `CHILD_OF` because users need to ask for a figure's
parents. It is the inverse **query view** of `PARENT_OF`, not a fourth stored
claim: `CHILD_OF(child, parent)` displays an existing
`PARENT_OF(parent, child)` claim with the same provenance. If a passage says
“X is the child of Y”, extraction stores `PARENT_OF(Y, X)` as **explicit**;
reversing the wording to the canonical orientation is normalization, not a
new genealogical inference. The view must retain the underlying claim ID and
must never be presented as a second independent source assertion.

## Explicit versus inferred

| Basis | Acceptance rule | Representation |
|---|---|---|
| **Explicit / source-attested** | The cited passage directly states the relation between identifiable figures. A single unambiguous local pronoun or reversed wording is allowed. The quoted evidence span must contain the relation phrase, and the passage must identify both endpoints. | Extracted `Claim` with canonical predicate, subject/object, `passage_id`, evidence span, and `basis = explicit` (Task 5.3 schema). |
| **Inferred / derived** | The relation follows from one or more other claims, a rule, another passage, or background knowledge, but is not directly stated in its own cited passage. | Never label as an extracted explicit claim. A future derived record needs its own basis, rule/version, and premise claim IDs. Its citation is the premise chain, not a fabricated passage span. No such records are emitted in the 10-passage pilot. |

Examples of **inference**, which the pilot must not silently store as direct
claims: deriving siblings from a shared parent; treating a spouse as the other
parent; deriving an ancestor from two parent links; or converting “reared” or
“nursed” into `PARENT_OF`. The passage
`pseudo_apollodorus_library_frazer_1921_xml:1.9.8` says Tyro was brought up by
Cretheus, but this does not make `PARENT_OF(Cretheus, Tyro)`. A betrothal or
love affair alone does not establish `SPOUSE_OF`; the marriage described in
`pseudo_apollodorus_library_frazer_1921_xml:1.9.28` can support a marriage
claim, while the betrothal wording alone cannot.

## Evidence and identity rules

1. The evidence span is text in one canonical passage, not a chunk summary,
   model paraphrase, or a quotation assembled from multiple passages. Task
   5.3 will define its exact JSON fields and offset convention.
2. The relation phrase and both figures must be identifiable in that passage.
   A pronoun is acceptable only when its antecedent is unambiguous within the
   same passage. If it depends on another passage, retain the candidate for
   review; do not mark it explicit yet.
3. A passage may report an alternative or attribute an account to another
   author. Preserve that attribution and the exact passage. Do not collapse
   an alternative into an agreed fact or delete an incompatible claim.
4. Repeated assertions in different passages or sources remain distinct
   claims with distinct provenance. Reverse wording of the same relationship
   in one passage must not create duplicate claims.
5. `PARENT_OF` is direct and non-transitive. `SIBLING_OF` and `SPOUSE_OF` are
   symmetric but non-transitive. Query traversal may reverse a symmetric edge
   without inventing an additional extracted claim.

## Boundary for Task 5.3

The claim schema should allow only `PARENT_OF`, `SIBLING_OF`, and `SPOUSE_OF`
as extracted predicates, require `basis = explicit` and canonical passage
evidence for accepted extracted claims, and reserve a distinct future shape
for derived relations with premise IDs. Do not accept `CHILD_OF`,
`DESCENDANT_OF`, `GRANDPARENT_OF`, or unsupported family roles as stored
extracted predicates. Task 5.7 validates endpoint types, normalized-pair
duplicates, and exact evidence spans; predicate direction remains a required
semantic review (see `docs/claim_validation.md`).
