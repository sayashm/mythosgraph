# Phase 8 evaluation metrics — Task 8.4

The scorer reads the fixed Task 8.3 run at
`data/answers/phase8/20261102_task83/` (run SHA-256
`486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3`)
and the reviewed answer/evidence labels (SHA-256
`1edbffdd68ea3ffc9791fadbbd3a4994bb62da707cf8385e35f50a0618e9c60b`).
`scripts/score_phase8.py` writes the per-question, ignored result to
`data/benchmarks/phase8/metrics_v1.json`. It refuses a changed run or gold file.
The scored file SHA-256 is
`3f4e7b20234f3d945470543f7dc0ee5d6aec6810a6976cc1b61641e5cf8c7b8f`.
No new model call is made during scoring.

## Rules

- **Answer correctness:** A correct answer includes all requested facts with
  source attribution and no contradictory extra claim. Partial gives at least
  one requested fact but misses another or adds a wrong detail. Invalid model
  outputs and abstentions on answerable questions count incorrect. For the 15
  unanswerable probes, only a clean `insufficient_evidence` response with no
  factual statements counts correct. The coding agent adjudicated the 59
  emitted Vector/Hybrid answers in `data/eval/phase8_answer_review_v1.json`.
  This is a single reviewer, not an independent human scoring pass.
- **Recall@K:** On each of the 45 answerable questions, take the union of
  canonical `passage_ids` in the top K retrieved candidates and divide the
  number of reviewed gold passage IDs found by the number of gold passage IDs.
  Report the mean of those 45 fractions. Hit@K is the share of questions with
  at least one exact gold passage. This is strict edition-specific matching;
  an equivalent passage in another edition does not match.
- **Citation accuracy:** The mechanical gold-passage precision is the share of
  used citation units on answerable questions whose passage IDs intersect the
  reviewed gold passages. The separate semantic statement-support rate is the
  share of emitted statements whose exact cited support quotes entail the
  whole statement, including source attribution, as judged by the coding
  agent. An excerpt cannot by itself prove absence from a whole source. The
  mechanically verified quote offsets do not establish semantic support.
  Both rates are conditional on emitted citations/statements; abstentions and
  invalid outputs have no denominator and are counted in answer accuracy.
- **Latency:** Per-question stage durations from the saved run, with median,
  mean and linearly interpolated p95. Shared retrieval is charged to both
  applicable conditions. These are warm, sequential observations from one run;
  they exclude process startup and do not measure three independent deployments.
- **Cost:** Estimate recorded Responses API usage at the [official GPT-5.4 Mini
  standard rates](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
  checked on 2026-11-02: $0.75/M input tokens and $4.50/M output tokens. The
  saved usage lacks cached-token detail, so this is a standard-list-price
  estimate, not an invoice. Local embedding, infrastructure and review labor
  are outside this API estimate.
- **Relations:** The public responses emitted zero structured `Relationships`.
  The project user approved seven source-bound direct family relations across
  six simple questions. The reviewed subset is
  `data/eval/phase8_relation_gold_v1.json`, bound to the exact candidate and
  source spans. Relation recall uses exact predicate, endpoints and passage
  provenance on these six questions. With zero predictions, precision is
  mathematically undefined. The full 60-question relation metric is **not
  reported** because the remaining prompts lack relation-target gold.
  The approved subset file SHA-256 is
  `0066dbb4d86e772c465681f7efac24cf81f3d9e5cd936947490a88d787ac6171`.

The reviewed relation subset is:

1. `SPOUSE_OF(Heracles, Hebe)` — Theogony 950 (`s03`)
2. `PARENT_OF(Autonoe, Actaeon)` — Library 3.4.4 (`s04`)
3. `PARENT_OF(Aristaeus, Actaeon)` — Library 3.4.4 (`s04`)
4. `PARENT_OF(Ariadne, Thoas)` — Epitome 1.9 (`s05`)
5. `PARENT_OF(Prometheus, Deucalion)` — Library 1.7.2 (`s07`)
6. `PARENT_OF(Echidna, Sphinx)` — Theogony 325 (`s08`)
7. `SPOUSE_OF(Deucalion, Pyrrha)` — Library 1.7.2 (`s09`)

This subset follows the project's explicit `PARENT_OF`/`SPOUSE_OF` claim
boundary and requires a single supporting passage. It excludes `s01` and
`s15`, whose reviewed evidence connects the named family relationship across
two passages, and group-parentage questions whose group endpoint is outside
the family-claim schema. These targets support a **subset** relation recall,
not a full-set relation precision/recall claim.

## Results

| Metric | Vector | Graph | Hybrid |
| --- | ---: | ---: | ---: |
| Strict correct, all 60 | 4 (6.7%) | 15 (25.0%) | 6 (10.0%) |
| Correct, 45 answerable | 2 | 0 | 2 |
| Correct abstentions, 15 unanswerable | 2 | 15 | 4 |
| Partial answers | 6 | 0 | 5 |
| Exact gold-passage macro Recall@1 / @5 / @10 / @20 | .211 / .431 / .676 / .765 | 0 / 0 / 0 / 0 | .211 / .431 / .676 / .765 |
| Exact gold-passage Hit@20 | 36/45 | 0/45 | 36/45 |
| Cited units matching gold passage (answerable) | 1/23 (4.3%) | N/A | 2/24 (8.3%) |
| Semantically supported emitted statements | 24/40 (60.0%) | N/A | 15/31 (48.4%) |
| Median / p95 latency, seconds | 2.68 / 4.68 | .0016 / .0028 | 2.73 / 4.12 |
| Recorded input / output tokens | 246,006 / 12,153 | 0 / 0 | 245,926 / 11,381 |
| Estimated standard-list API cost | $0.239193 | $0 | $0.235659 |
| Structured relations emitted | 0 | 0 | 0 |
| Relation precision / recall (reviewed six-question subset) | undefined / 0/7 | undefined / 0/7 | undefined / 0/7 |

Graph's 25% overall strict accuracy comes entirely from abstaining on every
question, including the 15 unanswerable ones. It answered none of the 45
answerable questions. The connected Neo4j snapshot had no approved claims or
reviewed account links; graph planning also returned `no_entity` for 40 prompts
and `unsupported` for 20. Hybrid's retrieved passage ranking was identical to
Vector's and contained no graph evidence. Separate model calls and different
retrieval-status fields in their prompts can explain output differences. This
run does not establish that Hybrid is better.

The low exact-passage citation overlap partly reflects the edition-specific
gold labels and broad whole-passage spans. It must not be read as a direct
estimate of semantic faithfulness; the separately adjudicated statement-support
rate addresses that question, with one coding-agent reviewer. Fifty-five
Vector/Hybrid outputs were invalid under the existing generator validator,
mostly because they failed to flag incomplete context. Task 8.5 should analyze
those errors and the retrieval misses in detail.

## Reproduce

```bash
uv run python scripts/validate_phase8_ground_truth.py
uv run python scripts/validate_phase8_relation_gold.py
uv run python scripts/score_phase8.py
uv run pytest -q tests/test_phase8_metrics.py
```
