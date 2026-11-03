# MythosGraph case study: evidence before family trees

**Project state:** 2026-11-03 · six English source editions · local prototype.
This is a report of the recorded experiments, not a claim that the system
solves Greek mythology question answering in general. The reviewed answer
labels, benchmark methods and limitations are linked below.

## The problem and working hypothesis

Greek myth questions often ask for a family relation, a chain of relations,
or accounts that disagree. A fluent answer can attach the wrong name to a
passage, merge two translations as independent witnesses, or turn one source's
account into a universal genealogy. A useful system must let a reader move
from each answer statement to its exact passage and edition, and must refuse
when that evidence does not support the requested fact.

The working hypothesis was conditional: **if** accepted, source-bound family
claims cover the question and the entity linker can reach them, combining
graph paths with retrieved text may improve relational and multi-hop answers
over text retrieval alone. The roadmap explicitly did not assume Hybrid would
win. A separate engineering question asked whether a small local extractor
could produce quote-anchored claims at usable quality and cost.

The evaluation did **not** test the central graph-benefit hypothesis. Its
Neo4j snapshot had zero approved family claims and reviewed account links;
the graph planner produced no executable plan on the 60 questions. Hybrid
received the same selected text evidence as Vector. The small score
difference between them could result from separate model calls and different
retrieval-status fields. It was not a measured graph contribution.

## Decisions that shaped the prototype

1. **A bounded, versioned corpus.** Six specific TXT, TEI XML and PDF
   editions have source IDs, upstream revisions and SHA-256 hashes in the
   [manifest](../data/sources.json). Ingestion retains passage references;
   PDF cleaning records exclusions, and chunk audits check source and offset
   coverage. The current corpus has 2,756 canonical passages and 2,138
   citation-safe chunks. The raw editions and derived text stay local while
   redistribution checks remain open.
2. **Evidence before graph import.** Extraction uses a quote-only claim
   schema and validates exact source spans, endpoint names and provenance.
   Claims are reified as Entity → Claim → Entity, with Claim → Passage →
   Source. Human semantic review is required before the accepted ledger can
   populate Neo4j. Alternatives stay as separate source assertions; a
   conflict link needs its own review metadata. The [graph schema](graph_schema.md)
   prevents a model proposal from becoming an unconditional family edge.
3. **Controlled retrieval and honest fallback.** Relational questions use a
   small set of graph query plans; vector search retrieves body chunks from
   Qdrant. Fusion budgets both channels, preserves omitted-item and upstream
   statuses, and passes only selected evidence to the generator. The
   [public response contract](hybrid_response.md) checks labels, exact
   support quotes, claim provenance and answer shape. Structural validation
   does not prove semantic entailment.
4. **A separate pilot and live interface.** The recorded 24-question pilot
   and hand-checked showcase graph are labelled as examples. Typed questions
   use the local FastAPI path and a Cytoscape graph built from that response
   alone. A graph outage keeps available text evidence visible; a retrieval
   failure is not presented as proof that the sources lack an answer. The
   [local run guide](phase9_local_run.md) documents both paths.

These choices traded breadth and automatic graph population for traceability
and an explicit review boundary. They also left the live graph with no
approved family evidence at evaluation time.

## Experiments and their controls

| Study | Setup | What it can answer |
| --- | --- | --- |
| [Chunking and embedding selection](chunking_comparison.md) | Three chunking strategies; three local embedding models and BM25 on 45 labelled retrieval questions | Which configuration retrieved these passages better under the stated corpus and query set |
| [24-question answer pilot](pilot_report.md) | Six selected passages per question; gpt-5.4-mini; every output inspected by the coding agent | A diagnostic baseline and error log, not an independent human accuracy estimate |
| [60-question paired comparison](phase8_baselines.md) | 15 simple, 15 multi-hop, 15 alternative-account, 15 unanswerable questions; fixed model, top-20 candidates, 12-item/12,000-character context budget; Vector, Graph and Hybrid | Performance of these three conditions on the frozen corpus and empty graph snapshot |
| [Error analysis](phase8_error_analysis.md) | Same saved 180 responses and reviewed answer labels; no new model calls | First observable failure and overlapping diagnostic flags, not certain causal attribution |
| [100-passage extraction comparison](phase8_local_cloud_extraction.md) | Fixed passages, prompt and quote schema; local Qwen3-1.7B-4bit and cloud gpt-6-luna | Quote anchoring and validator yield under two different decoding interfaces, not graph-answer quality |

The 60 prompts were frozen before the paired run. The user supplied answers
to all 60 and accepted source-based corrections before scoring; the coding
agent anchored exact source spans and later adjudicated emitted answer
meaning. This is one review chain, not an independent multi-annotator study.
The [ground-truth report](phase8_ground_truth_review.md) records 45
answerable and 15 unanswerable labels, 68 anchored spans, and the limits of
negative-evidence screening. The seven direct relation targets cover only
six questions, so full-set relation precision/recall is not available.

## What the recorded results actually showed

| Measure | Vector | Graph | Hybrid |
| --- | ---: | ---: | ---: |
| Strict correct, all 60 | 4 | 15 | 6 |
| Correct on 45 answerable questions | 2 | 0 | 2 |
| Correct abstentions on 15 unanswerable questions | 2 | 15 | 4 |
| Exact gold-passage macro Recall@20 | 0.765 | 0 | 0.765 |
| Semantically supported emitted statements | 24/40 | N/A | 15/31 |
| Structured relations emitted | 0 | 0 | 0 |
| Recall on seven reviewed relation targets | 0/7 | 0/7 | 0/7 |

The Graph column's 15/60 comes entirely from abstaining on all questions;
it answered none of the 45 answerable ones. Its relation precision is
undefined because no relation was predicted. Vector and Hybrid retrieved
identical candidates and selected identical passage evidence in this run.
The [scoring report](phase8_evaluation_metrics.md) gives the exact rubric,
latency, token counts and historical API list-price estimates. Those costs
exclude local infrastructure and review labor and are not current price
quotes.

The earlier 24-question Vector pilot had 20 correct, two partly correct and
two incorrect answers under a coding-agent review. Its strong-looking
20/24 figure should not replace the harder 60-question result: the sets,
answer contract and review setup differ. The pilot found missed context,
wrong person attribution and inference beyond cited text.

The 100-passage extraction run produced 24 local and 340 cloud proposals.
None of the local proposals had fully anchorable quotes. The cloud run had
238 fully anchored proposals, but only 12 passed the mechanical gate to
semantic review. **None were approved or imported.** On the ten pilot
passages with 22 prewritten triples, cloud anchored output matched 13,
while local anchored output matched zero. Cloud strict schema enforcement
and local free generation differ, so the validity gap is partly an interface
comparison. The [extraction report](phase8_local_cloud_extraction.md)
contains this caveat and the exact run identifiers.

## Where the system failed

- **Retrieval and context selection:** The exact reviewed gold passage was
  absent from Vector/Hybrid top 20 for 9/45 answerable questions. On another
  18/45 it was retrieved but omitted from the final context. Edition-specific
  gold matching is strict; equivalent evidence from another edition can still
  support an answer. Increasing top K alone would not repair the selection
  failures.
- **Answer contract:** 55 Vector/Hybrid outputs were marked invalid by the
  generator validator. Fifty-two carried the incomplete-context rule
  failure: the model failed to flag that the budget had omitted evidence.
  None was an invalid-JSON parse failure.
- **Meaning and attribution:** Exact quote and label checks did not prevent
  unsupported statements. The coding-agent review found support for 24/40
  Vector and 15/31 Hybrid emitted statements, with at least one unsupported
  statement in 16 answers from each condition. One answer about Rhea drew
  on a Metis–Athena passage; another mixed Deucalion-related passages about
  different figures. These are concrete wrong-entity/source risks, not a
  measured linker error rate.
- **Graph readiness:** The Phase 8 snapshot had no accepted claims. The
  planner reported 40 no-entity and 20 unsupported or narrative-route
  questions; none reached an executable graph query. Even the six
  relation-subset prompts lacked a ready graph plan. Importing claims alone
  would therefore not establish hybrid benefit without registry and routing
  work.

These are observations from a frozen run. They do not prove a universal
ranking of Vector, Graph and Hybrid RAG.

## What shipped and what remains

Phase 9 added a local FastAPI interface, live React question view, evidence
graph, distinct no-answer and service-failure states, and a fresh-checkout
[run guide](phase9_local_run.md). The interface lets a reader inspect an
answer's selected passages, editions, accepted claims and reviewed
alternative accounts when present. Browser checks used local mock responses;
they were UI checks, not new semantic answer evaluation. No public
deployment was made because source-redistribution and access questions
remain open.

The next measured development pass should:

1. Repair the incomplete-context generation rule and test clean abstentions.
2. Re-rank/select context with source and entity awareness, then rerun the
   same frozen evaluation without replacing the old run.
3. Expand and review the entity registry and question grammar, semantically
   review source-bound claims, import accepted claims, and record graph
   coverage before a new paired run.
4. Add independent meaning-level citation review and separate relation gold
   for more of the 60 questions.

Until a graph-populated run exists, the hybrid-improvement hypothesis is
**unresolved**. The current prototype demonstrates traceable data flow and
inspectable evidence, while its measured answer quality and graph coverage
remain limited.

## Reproducibility and limits

The frozen question set is
[phase8_questions_v1.json](../data/eval/phase8_questions_v1.json); the
[answer gold](../data/eval/phase8_ground_truth_v1.json) and
[six-question relation gold](../data/eval/phase8_relation_gold_v1.json)
are versioned. The paired run digest is
486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3;
the scored report digest is
3f4e7b20234f3d945470543f7dc0ee5d6aec6810a6976cc1b61641e5cf8c7b8f.
The raw run records are ignored because they include source text and API
identifiers. A fresh checkout can rebuild the local corpus and inspect the
published methods, but reproducing the exact scored run requires its saved
raw records or a new paid run with its own model outputs and review.

The corpus contains only six English editions, two PDF rights reviews remain
limited, whole-passage gold spans are broad, and coding-agent semantic
adjudication is not independent human review. Structural citation validity
is not proof that an answer follows from the source. These limits apply to
every headline number above.
