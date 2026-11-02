# Phase 8 question set — Task 8.1

The versioned set is `data/eval/phase8_questions_v1.json`. It contains 60
English questions, 15 in each design category:

| Category | Intended challenge |
|---|---|
| `simple` | One direct fact or relation from a named work. |
| `multi_hop` | Combine at least two facts, relations, or narrative steps. |
| `alternative_accounts` | Keep distinct accounts and their attributions separate. |
| `unanswerable` | Abstain when the named source or six-edition corpus lacks the requested detail. |

These are **design categories**, not reviewed correctness labels. The set has no
expected answer, gold relation, relevant passage, or model output. The
`ground_truth_status` is `pending_independent_human_review`. Questions were
written after reading the source corpus and project reports, without running
the Vector, Graph, or Hybrid answering pipelines on them. Exact normalized
question text does not repeat the earlier 24-question answer pilot or the
45-question retrieval benchmark. Some subjects overlap those earlier sets, so
this is a new question set rather than a claim of complete topical independence.

The `alternative_accounts` prompts refer to alternatives actually expressed
in the Library or Epitome, including attributed accounts within a single work.
Their wording asks the system to report accounts separately; the category does
not claim that a human has approved a `CONTRADICTS` graph link. It also does
not count the TXT/XML copies of Evelyn-White or the PDF/XML copies of Frazer as
independent corroboration. The `unanswerable` category is provisional until
the full canonical corpus is checked in Task 8.2. A reviewer may correct or
replace a flawed question in a new set version, recording the change before
running baselines.

## Validation and freeze

The set pins the SHA-256 of tracked `data/sources.json`:
`14a15980cf632a43b1bcb2db3dfc5dd456b0df4feca870baf7892042b164c1b6`.
This identifies the six source editions, not the processed chunk or graph
snapshot; Task 8.3 must pin those separately. The validator checks version,
manifest hash, exact fields without answer/evidence leakage, unique IDs and
normalized text, at least 50 questions, and at least 10 in each category:

```bash
uv run python scripts/validate_phase8_questions.py
```

The Task 8.1 set SHA-256 is
`96aa454ab6de64b03125d2a921ccc617852dcaf1245a1c244f71f2ad7c830cfa`.
Keep this file and hash fixed for a given evaluation run. If a human review
changes a question, create a new version and retain this one for traceability.

## Next review gate

Task 8.2 needs an independent human review of every question against the
canonical passages, before any scored answer run. Record answerability, an
accepted answer or justified abstention, exact supporting passage IDs and
quotes, and explicit versus derived relations. Preserve separate source
accounts and unresolved disagreements. The reviewer should check every
`unanswerable` prompt against the full six-edition corpus, not infer absence
from one failed retrieval. Resolve ambiguous wording and document exclusions
or revisions. Store the reviewed labels separately from this question file so
the same frozen prompts can be used for all three baselines.

Production Neo4j currently contains the six catalog editions but no approved
family claims or reviewed conflict links. That coverage state must be recorded
with the later baseline run. Empty graph results cannot establish agreement
between sources, and comparison metrics must separate missing graph data from
retrieval or reasoning errors. Task 8.3 should use the same fixed question set,
answering model, corpus snapshot, budgets, and scoring rules for each approach,
and report results by category as well as overall.
