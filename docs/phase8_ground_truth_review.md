# Phase 8 ground truth — Task 8.2

Task 8.1 froze 60 prompts in `data/eval/phase8_questions_v1.json`. The reviewed
answer labels are in `data/eval/phase8_ground_truth_v1.json`: 45 answerable and
15 unanswerable. The coding-agent draft remains in
`data/eval/phase8_review_draft_v1.json` for provenance. The reviewed file pins
the question-set SHA-256, source manifest, and all six canonical output SHA-256
values. It has not been used to score Vector, Graph, or Hybrid systems.

The project user supplied 60 answers in one pasted text submission, before any
scored baseline run, and later accepted the source-based corrections. The user
is identified in provenance as `codex_chat_user`; no personal name was
supplied. The source corrections include separating editorial notes from the
main narrative, restoring omitted alternative accounts, and abstaining on
the out-of-corpus Norse question. The user's submitted text is not redistributed
in the tracked file; its SHA-256 is recorded in the review provenance.

The agent anchored 68 exact evidence spans against the pinned canonical
passages. Twenty-two are targeted quotes and 46 cover whole passages. The
tracked file stores offsets and quote SHA-256 hashes rather than the source
text. Whole-passage spans are broad; Phase 8 citation metrics must report this
granularity and should not imply that every sentence of a long passage was
reviewed. The user's answer judgments and acceptance of the corrections do
not constitute a second independent annotator or a separate human audit of
every character span. The validator proves source binding and exact text
identity, not semantic entailment.

For each abstention, the file records the named source scope and how many
passages were screened, including notes and cleaned PDFs. The user asserted
that the requested details were not stated; the agent checked the relevant
passages and ran broad full-scope pattern screens. Negative evidence is not a
mathematical proof of absence. In particular, Epitome 7.14 counts a group
sent to Circe, not the exact ship's crew at the later Sirens passage (u14).
The Thor answer to u15 was corrected to source-scoped abstention.

## Review materials and validation

Generate the local packets from the pinned corpus:

```bash
uv run python scripts/render_phase8_review_packet.py
```

The command writes two ignored local files under `data/eval/review_packets/`:

1. `phase8_blind_review_v1.md` lists all 60 questions with blank fields. The
   human answer submission was made before the later correction packet.
2. `phase8_candidate_evidence_v1.md` shows the coding-agent answer, passage
   locators, full local passage text, review flags, and the full source scope
   to check for each provisional abstention. Compare it only after the blind
   pass.

Validate the reviewed labels and exact offsets with:

```bash
uv run python scripts/validate_phase8_ground_truth.py
```

The validator checks 60 labels, source/question hashes, six canonical output
hashes, answer versus abstention shape, and all exact source spans. The
ground-truth file SHA-256 is
`1edbffdd68ea3ffc9791fadbbd3a4994bb62da707cf8385e35f50a0618e9c60b`.
It does not call an answering model or mutate Neo4j/Qdrant.

## Evaluation scope for Task 8.3

Production Neo4j still has no approved family claims or reviewed conflict
links. Later baseline runs must record graph coverage and cannot interpret
empty graph results as source agreement. Keep the answering model and
evaluation settings fixed across baselines as Claude's handoff advised.

The answer labels include no separately adjudicated relation-target layer.
Do not report relation precision/recall from this file alone; that metric
requires a versioned relation gold layer. The source-specific scoring notes
for `m12` and `c03` keep the Library narrative separate from Frazer's editorial
notes. `m14` records that Pelias sent Jason on the quest, whereas Aeetes set
conditions; the original question wording compresses these steps.
