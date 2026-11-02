# Question intent routing — Task 7.1

```bash
PYTHONPATH=src uv run python scripts/classify_question.py 'Who are the parents of Zeus?'
PYTHONPATH=src uv run python scripts/classify_question.py 'Why did Cronus swallow his children?'
```

`hybrid/routing.py` implements deterministic router version 1.0 without a
model, network call or database dependency. It returns category, planned
retrieval channels, reason codes, an uncertainty flag and the graph-empty
fallback policy. Unicode NFKC/whitespace normalization and Persian Arabic-letter
variants are handled. English and common Persian cues are recognized.

| Intent | Planned retrieval | Example |
|---|---|---|
| relational | graph, with vector fallback if evidence is absent | Who are Zeus's parents? |
| narrative | vector | Describe Heracles's labours. |
| hybrid | graph and vector | Why did Cronus swallow his children? |
| unclear/unrecognized | graph and vector, uncertain=true | Zeus? |

Family and kinship terms identify relational intent. Narrative/action, time,
place or explanation cues combined with kinship use hybrid retrieval, as do
source comparisons. Source-specific wording uses hybrid to retain the actual
passage and attribution context. Unknown intents use both channels; the router
does not classify them as factual answers or decide that they are in scope.

The result is a retrieval plan, not a claim that graph data exists. Currently
Neo4j has six catalog sources and no approved family claims. Phase 7 retrieval
must apply the vector fallback and evidence-only answer rules. The router does
not execute retrieval, link entity names, generate Cypher or answer questions.
Entity linking is Task 7.2; controlled graph/vector retrieval is 7.3/7.4.
The existing Phase 4 GroundedAnswerer stays a vector baseline.

This is an explainable lexical baseline, not a trained semantic classifier.
Unseen paraphrases, negation, quoted words and metaphorical kinship can be
misclassified; unsupported languages fall back to uncertain hybrid. Cues alone
do not resolve whether a particular family relation is explicitly supported
by the schema. Tests are authored regression cases, not an independently
annotated accuracy benchmark. Phase 8 should evaluate routing on held-out
questions and record retrieval/answer consequences.
