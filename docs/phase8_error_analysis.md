# Phase 8 error analysis — Task 8.5

This analysis is tied to the frozen Task 8.3 run (SHA-256
`486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3`)
and Task 8.4 answer/relation reviews. Run
`scripts/analyze_phase8_errors.py` to regenerate the ignored, per-response
`data/benchmarks/phase8/error_analysis_v1.json` (SHA-256
`770f86fa361e4cb0301f73804a8cbd6605d3c358a1d1946917ca256f7eeef2a5`).
It contains one row for each of the 180 method/question responses, with
validation messages, graph-plan status, first exact-gold rank, whether an exact
gold passage reached the final context, semantic citation-support counts, and
diagnostic flags. No model or database write is involved.

The **triage bucket** is an exclusive way to locate the first observable issue
for review. It is not a causal verdict: exact passage IDs are edition-specific,
the gold contains broad spans, and a different edition can carry an equivalent
answer. Diagnostic flags can overlap and must not be added together as unique
failures.

| Triage bucket | Vector | Graph | Hybrid |
| --- | ---: | ---: | ---: |
| Correct by Task 8.4 rubric | 4 | 15 | 6 |
| Model output invalid | 27 | 0 | 28 |
| Exact gold passage absent from top 20 | 9 | 0 | 9 |
| Exact gold retrieved, absent from selected context | 8 | 0 | 8 |
| Nonempty statement on unanswerable question | 12 | 0 | 9 |
| Graph not ready on answerable question | 0 | 45 | 0 |

## Stage findings

### Parsing and ingestion

The existing ingestion audit passes for six documents and 2,756 passages;
Task 8.2 exact source-span validation also passes. Among the 55 invalid model
outputs, none has an invalid-JSON parse error. These checks do not establish
that OCR and source segmentation are semantically flawless. The frozen answer
run does not contain enough provenance to attribute a wrong answer to a
specific PDF or TEI parser defect, so **no source-parsing root cause is
confirmed** here. The 55 invalid outputs are generator validation failures,
not evidence of failed source parsing.

### Retrieval and context selection

On the 45 answerable questions, the strict gold passage appears in the Vector
and Hybrid top 20 for 36 and in the selected answer context for only 18.
Nine have no exact gold passage among the top 20; another 18 retrieve one but
do not select it. Both conditions have identical candidate rankings and
selected evidence because the graph contributed no claims. All 60 Vector and
all 60 Hybrid contexts have `incomplete=true`; each condition omitted 956
candidate items across the run under the 12,000-character / 12-item budget.
Gold passage first ranks among answerable questions: 21 at ranks 1–5, 12 at
6–10, 3 at 11–20, and 9 absent. Some omissions occur even at ranks 4–5,
so increasing top K alone cannot fix context selection.

Exact edition matching is deliberately strict. `c10/vector` correctly gave
both Cretan-bull accounts from the Library PDF while the gold passage is the
Library XML (`2.5.7`); `s09/hybrid` correctly identified Pyrrha from the PDF
while the gold is Library XML (`1.7.2`). Both have no exact gold passage in the
selected context. The strict omission counts are **diagnostic coverage checks,
not proof that equivalent evidence was absent**.

### Entity linking and graph routing

The graph planner returned `no_entity` for 40 questions, unsupported question
shape for 14, and the narrative vector route for 6. None reached a ready graph
plan. On the six human-reviewed relation-subset questions, `s03` has an
unsupported shape, while `s04`, `s05`, `s07`, `s08`, and `s09` have no curated
entity match. Thus loading claims alone would still leave these six prompts
unanswered by the present graph route. These statuses are planner observations;
`no_entity` on a narrative question is not automatically a user-facing error.

Vector retrieval has a separate name-resolution risk: in `m03`, the model
combined the Deucalion–Pyrrha passage with a different Deucalion's children
from Library `3.3.1`, then missed Prometheus and Pyrrha's parents. In
`c12/hybrid`, a Library passage about Heracles and Hippolyte was used for a
question about Theseus and the Epitome's alternative Amazon names. These are
concrete wrong-entity/wrong-event selections; a formal linker accuracy rate
cannot be computed from this run.

### Extraction and graph population

The captured Neo4j snapshot has zero Source, Passage, Entity, or Claim nodes
and zero reviewed account links. The seven approved relation targets in the
Task 8.4 subset therefore have no corresponding graph evidence; all three
methods emitted zero structured relationships. Subset recall is 0/7 and
precision is undefined. The run cannot isolate extraction-model quality from
missing import, acceptance review, entity registry coverage, and graph routing.
This is a graph-readiness gap, not evidence that the source editions agree.

### Answer generation and reasoning

Of 55 Vector/Hybrid invalid outputs, 52 contain the validator message
`Incomplete context requires insufficient evidence`. Every Vector/Hybrid
context was marked incomplete because candidates were omitted, but the model
often failed to set the corresponding response flag. The remaining three
invalid responses concern support quotes or evidence labels (`s09/vector`,
`u03/hybrid`, `u13/vector`). No invalid-JSON message occurred.

The model emitted nonempty statements on 12 of 15 unanswerable probes in
Vector and 9 of 15 in Hybrid. Some statements say the requested detail was
not supplied, but place that refusal-like claim inside a cited factual
statement instead of a clean abstention. `u07/vector`, for example, describes
Icarus's fall while the question asks for an age absent from the source.
These are abstention/control failures under the frozen rubric; they are not
all fabricated factual claims.

For answerable questions, 43/45 responses in each Vector and Hybrid condition
were not fully correct. `s01/vector` answered a question about Rhea with a
Metis–Athena passage; `s08/vector` gave Echidna correctly but added the
Library's Typhon account to a question specifically about the Theogony, whose
reviewed passage instead pairs Echidna with Orthus. `m12/hybrid` is a positive
control: it correctly links the Library's Typhon parentage to Heracles's first
labour with source attribution. Separate Vector and Hybrid calls used different
upstream-status fields, so their small score difference is not a graph benefit.

### Citations

The response contract verified citation IDs, exact quotes, and passage
offsets, yet the Task 8.4 coding-agent review found at least one unsupported
statement in 16 Vector answers and 16 Hybrid answers. Statement-level support
was 24/40 and 15/31, respectively. An excerpt cannot prove a negative claim
about a whole source: `c04/vector` cited an Andromeda passage for a statement
that Perseus's conception was absent. `s11/vector` attributed a Sterope account
from the Library PDF to the Epitome, which names Melpomene. The exact
gold-passage citation overlap of 1/23 and 2/24 is narrower than semantic
support because gold passages are edition-specific; neither statistic should
be presented alone as general citation accuracy.

## Priorities for the next development pass

1. Repair the incomplete-context generation contract and test clean refusals
   and partial answers. It accounts for 52 validation failures in this run.
2. Re-rank or select context with source and entity awareness. Eighteen
   answerable questions had an exact gold passage in top 20 but not in the
   selected context, and name collisions produced clear wrong-entity examples.
3. Expand the curated entity registry and supported question shapes, then
   import and review source-bound graph claims. The current graph has no data
   and the six relation-subset prompts have no ready plan.
4. Add semantic citation checks for source attribution and refusal-like
   statements. Exact quote validation alone accepted unsupported claims.

These are remediation priorities inferred from this one frozen run, not
verified improvements. Re-run the held-out benchmark only after a versioned
system change; preserve the current run for comparison.

## Reproduce

```bash
uv run python scripts/analyze_phase8_errors.py
uv run pytest -q tests/test_phase8_errors.py
```
