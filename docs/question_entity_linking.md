# Question entity linking — Task 7.2

```bash
PYTHONPATH=src uv run python scripts/link_question_entities.py 'How are Hercules and Perseus related?'
```

`hybrid/entity_linking.py` finds curated registry spellings in question text
and resolves them through the Phase 5 EntityRegistry. It returns linker
version 1.0, mention text with zero-based end-exclusive original-question
spans, resolution status, candidate IDs, reasons and distinct resolved IDs in
mention order. The CLI includes the registry SHA-256 for reproducibility.

Matching uses the same NFKC, case-folding and whitespace normalization as the
registry, with word boundaries and longest-match overlap handling. Repeated
mentions keep their separate spans while resolved IDs are deduplicated.
Possessives and punctuation around names are supported; substring matches
inside longer words are rejected. No fuzzy spelling, transliteration,
background mythology or model-generated identity is used.

The public registry mention_names method exposes normalized curated spellings;
the linker never accesses private resolution rules. Only automatic aliases
resolve from question text. Contextual names, including Sky/Earth and both
Cerberus identities, return needs_clarification with candidates. A question's
words such as "hound" or a quoted passage ID do not grant curated source
context. No passage ID or model type hint is supplied to the resolver.

Aggregate statuses are linked, needs_clarification or no_match. If even one
matched mention is unresolved, the result requires clarification even when
other IDs resolve. Later retrieval should use clarification/vector fallback
rather than silently dropping that ambiguity. A resolved ID does not imply
that Neo4j contains approved claims for that entity.

Coverage is explicitly curated_mentions_only. The 17-identity seed cannot
detect every unknown name: "Zeus and Ares" matches Zeus but does not recognize
Ares. Thus linked describes the matched mentions, not completeness of the
question's entity set. Future query planning must check expected argument
counts and retain vector fallback for unsupported/ambiguous questions. The
registry currently has English/Latin spellings; Persian question routing does
not imply Persian name transliteration support. Pronouns are not linked.

No retrieval or answering is executed in this task. The Phase 4 baseline is
unchanged. Tests cover aliases, homonyms, common-word context requirements,
repetition, Unicode offsets, possessives, word boundaries, multiword overlap,
unknown-name coverage and input bounds. They are authored regression cases,
not an independently annotated linking-accuracy estimate. Controlled graph
retrieval integration is Task 7.3.
