# Entity types for knowledge extraction

**Task:** 5.1 — define entity types with examples

**Status:** design contract for the family-relationship MVP

**Date:** 2026-11-01 (Europe/Brussels)

## Scope and representation

An `Entity` is a named, distinguishable referent. Its `type` is one primary value
from the vocabulary below. A name mention in a passage is evidence that a name
occurs there; it is not by itself proof of identity, type, or a relationship.
The examples below are anchored to local canonical passage IDs, but their type
labels are curation decisions for the pilot, not claims made by those passages.

The Phase 5 family-relationship pilot extracts **figures**: `Deity`, `Titan`,
`Hero`, `MythologicalBeing`, and `Person`. `Place` and `Event` are defined so
later extraction can use the same vocabulary, but are outside the family-claim
pilot. `Work` and `Passage` are provenance nodes, created from the existing
source manifest and passage records, never invented by an LLM. A source's
`source_id` and a passage's `passage_id` remain the canonical provenance keys.

## Controlled vocabulary

| Type | Meaning and decision rule | Anchored example |
|---|---|---|
| `Deity` | A named god or goddess who is not classified as a Titan. Use for an individual, not a collective such as “the gods.” | Zeus; `hesiod_theogony_perseus_xml:10` names Zeus and Hera. |
| `Titan` | A named member of the Titan generation. This takes precedence over `Deity` as the single primary type. It does not mean the figure lacks divine status. | Cronus and Rhea; `pseudo_apollodorus_library_frazer_1921_xml:1.1.3` names the Titans and Titanides. |
| `Hero` | A named mythic human or part-human figure conventionally treated as a hero. Use a stable curated identity; do not infer heroic status solely from a deed in one sentence. | Heracles/Hercules; `pseudo_apollodorus_library_frazer_1921_xml:2.5.12` calls the figure Hercules and describes a labour. |
| `MythologicalBeing` | A named nonhuman mythic figure that fits none of the more specific figure types. A species, group, or epithet alone is not an individual entity. | Cerberus, the hound; `hesiod_theogony_perseus_xml:310`. |
| `Person` | A named human figure in the narrative with no justified `Hero` label. This is a narrative type, not a claim that the figure was historical. | Danae; `pseudo_apollodorus_library_frazer_1921_xml:2.2.2`. |
| `Place` | A named location. Do not confuse a place name with a same-named figure or an origin epithet. Deferred for the family pilot. | Mount Helicon; `hesiod_theogony_perseus_xml:1`. |
| `Event` | A distinguishable named or clearly delimited occurrence, not every verb or relationship mention. Deferred for the family pilot. | The battle with the Titans, mentioned in `pseudo_apollodorus_library_frazer_1921_xml:1.2.3`; event identity is not yet resolved. |
| `Work` | An authored text or edition from the source manifest, not a character mentioned in text. This is provenance metadata. | *Theogony* in `data/sources.json` under `hesiod_theogony_perseus_xml`. |
| `Passage` | An existing, citable text unit with a stable `passage_id`. This is provenance metadata. | `pseudo_apollodorus_library_frazer_1921_xml:1.1.3` (`Library 1.1.3`). |

## Classification rules

1. Use exactly one primary type for a resolved figure. The priority for
   overlapping categories is `Titan` before `Deity`, and `Hero` before
   `Person`. `MythologicalBeing` is the fallback for a named nonhuman figure,
   not a catch-all for uncertain identity.
2. Preserve the surface name in the mention record. A canonical name and
   aliases belong to entity resolution (Task 5.6), so a matching string must
   not silently merge two referents. `Heracles`/`Hercules`,
   `Cronus`/`Cronos`, and `Sky`/`Uranus` are candidate alias pairs for review.
3. Resolve identity in context. `Cerberus` in the Theogony passage above is a
   hound; `pseudo_apollodorus_epitome_frazer_1921_xml:7.28` also lists a
   person named Cerberus. These must not be merged on spelling alone.
4. Do not promote a generic title, plural group, epithet, pronoun, or
   relational role (“father”, “daughter”) to an individual entity without a
   named referent. Keep unresolved or ambiguous mentions for review.
5. A source can give different genealogies or descriptions for the same
   figure. The entity type is only a classification; source-dependent facts
   will be separate evidence-backed `Claim` records (Tasks 5.2–5.8).
6. Extraction must point to a canonical `passage_id`. A chunk may help locate
   evidence, but its `chunk_id` is not a replacement for passage provenance.

## Decisions for the next tasks

- Task 5.2 will define relation predicates and direction; this document does
  not infer reciprocal or transitive relationships.
- Task 5.3 will encode the controlled vocabulary and evidence fields in the
  claim schema. A type or identity that cannot be justified should be marked
  unresolved for review rather than forced into an accepted claim.
- The 10-passage pilot in Task 5.5 should include at least one alias and one
  ambiguous same-name case so these rules are exercised.
