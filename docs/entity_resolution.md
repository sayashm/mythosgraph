# Curated entity resolution seed

**Task:** 5.6 — resolve reviewed name variants without merging homonyms

**Registry version:** `1.0` in `data/entity_registry.json`

**Date:** 2026-11-01 (Europe/Brussels)

The registry gives stable, source-independent `entity_id` values to a small
set of figures needed for the family MVP. It contains 17 curated identities,
18 automatic names, and four passage-contextual names. It is a seed, not a
complete catalogue of the corpus. A name absent from it remains `unknown`;
the resolver never creates an ID from a spelling.

## Reviewed alias decisions

| Names | Identity rule | Local evidence checked |
|---|---|---|
| Heracles / Hercules | Both automatic names for `entity:heracles` (`Hero`). | Heracles in `hesiod_theogony_perseus_xml:950`; Hercules in `pseudo_apollodorus_library_frazer_1921_xml:2.7.5`. |
| Cronus / Cronos | Both automatic names for `entity:cronus` (`Titan`). | Cronus in `pseudo_apollodorus_library_frazer_1921_xml:1.1.3`; Cronos in `hesiod_theogony_perseus_xml:1`. |
| Alcmena / Alcmene | Both automatic names for `entity:alcmena` (`Person`). | Alcmena in `hesiod_theogony_perseus_xml:950`; Alcmene in `hesiod_theogony_perseus_xml:525`. |
| Uranus / Sky; Gaia / Earth | Uranus and Gaia are automatic names. The common words Sky and Earth require a curated passage context; `Library 1.1.1` resolves them to `entity:uranus` and `entity:gaia`. | `pseudo_apollodorus_library_frazer_1921_xml:1.1.1:note:1` explicitly pairs Sky (Uranus) and Earth (Gaia); the body passage `:1.1.1` uses Sky and Earth as figures. |
| Cerberus | Never resolve by spelling or a model-supplied type alone. The hound and the person in the Epitome list have different IDs. | Hound: `hesiod_theogony_perseus_xml:310` and `pseudo_apollodorus_library_frazer_1921_xml:2.5.12`. Person in a name list: `pseudo_apollodorus_epitome_frazer_1921_xml:7.28`. |

The remaining automatic names are the initial MVP figures plus Hebe and
Hephaestus. Their type labels follow `docs/entity_types.md` and are curated
classifications, not claims that a particular passage proves the type. The
registry does not resolve every name in the Task 5.5 pilot: several names
need separate curation or disambiguation before graph import. Against the 25
saved pilot candidates (50 subject/object mentions), 24 mentions resolve and
26 remain unknown. This count measures registry coverage, not claim quality;
all 25 pilot claims still fail the exact-span gate.

## Resolver behavior

`load_entity_registry(path)` validates the registry and returns an
`EntityRegistry`. `resolve(name, passage_id=..., type_hint=...)` returns:

| Status | Meaning |
|---|---|
| `resolved` | Exactly one reviewed automatic name or passage-context rule applies, and any supplied type hint agrees. Returns its stable ID. |
| `needs_review` | A known name lacks its required context, is shared by multiple identities, or conflicts with the type hint. Returns candidate IDs without selecting one. |
| `unknown` | No reviewed name is registered. Returns no ID. |

```python
from pathlib import Path

from mythosgraph.extraction.entity_resolution import load_entity_registry

registry = load_entity_registry(Path("data/entity_registry.json"))
assert registry.resolve("Hercules").entity_id == "entity:heracles"
assert registry.resolve("Cerberus").status == "needs_review"
```

Normalization applies Unicode NFKC, case folding, and whitespace collapse.
There is no fuzzy match, transliteration, suffix stripping, or automatic alias
discovery. A model's `entity_type` can veto an otherwise valid match, but it
cannot choose between homonyms. For contextual names, the given canonical
passage ID must be one of the reviewed IDs in the registry. Registry loading
rejects duplicate entity IDs, automatic-name collisions, and a context
assigned to two identities for the same name.

## Boundary with claims

Resolution links a mention to an identity only. It does not validate the
model's character offsets, relationship direction, attribution, or evidence.
The Task 5.5 model outputs still have zero fully valid claims because their
offsets failed; this resolver does not repair or accept them. Task 5.7 must
require exact spans and a `resolved` result for both endpoints before an
extracted claim can be considered for acceptance. It must retain the original
surface names and passage IDs alongside the resolved IDs, so future registry
changes can be audited without rewriting source evidence.
