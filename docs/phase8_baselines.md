# Phase 8 paired baselines — Task 8.3

The runner executes all 60 frozen questions in their original order for three
retrieval conditions. It reads the reviewed answer file only to validate the
benchmark identity and corpus hashes before the run; it never passes answers or
gold evidence to retrieval or generation. Each question gets one graph retrieval
and one vector retrieval, reused as the raw candidates for the three conditions.

| Condition | Retrieval supplied to the common fusion and answer generator |
| --- | --- |
| Vector | Qdrant body chunks only |
| Graph | Neo4j approved claims and reviewed account links only |
| Hybrid | Production graph routing plus vector retrieval when required |

All conditions use `fuse_context`, `generate_answer`, and `build_response` with
the same context limits and requested model. Vector and Hybrid make separate
model calls because the exact prompt includes their different retrieval status,
even if their selected passage texts happen to match. An invalid model output
remains `invalid_output` and is not repaired by the runner. A missing graph or
vector service aborts the paired run instead of recording a false abstention.

Run from the repository root:

```bash
docker compose --env-file .env up -d qdrant neo4j
HF_HUB_OFFLINE=1 uv run python scripts/run_phase8_baselines.py \
  --model gpt-5.4-mini --run-dir data/answers/phase8/20261102_task83
```

The ignored run directory contains `manifest.json` and one JSON record per
question. Repeating the command with the same `--run-dir` resumes completed
questions only when the manifest matches the current settings and data hashes.
Verify all 180 method responses and print an unscored status/usage summary with:

```bash
uv run python scripts/audit_phase8_baselines.py data/answers/phase8/20261102_task83
```

The manifest records question and reviewed-label hashes, source manifest,
entity registry, vector index and embedding provenance, graph node counts and
reviewed-link count, prompt/fusion/planner versions, model request and retrieval
budgets. Per-question records preserve the three validated public responses,
raw graph retrieval, ranked vector candidates, selected context IDs, and stage
durations. They are intentionally excluded from Git because they contain source
text and API response identifiers; the report records their digest and summary.

The currently connected Neo4j graph has zero approved claims and zero reviewed
account links. Graph-only will abstain on substantive questions; Hybrid cannot
demonstrate a graph contribution in this snapshot. This is a data coverage
limitation, not a finding that the source editions agree or that graph retrieval
is generally ineffective. Task 8.4 will score answer, citation and retrieval
outcomes against the reviewed labels; this task records baseline outputs only.

## Completed run: `20261102_task83`

The audit found exactly 60 paired question records and 180 schema-valid public
response objects. The run digest (SHA-256 over sorted filename/file-hash lines)
is `486a3b855b4a7946b3b9b1969c30af2e1f993ed5f464c71ac3ba179540d4eae3`.
The requested model was `gpt-5.4-mini`; all paid responses reported
`gpt-5.4-mini-2026-03-17`. The vector index held 2,138 points and provided 20
body-chunk candidates for every question in both Vector and Hybrid. The graph
snapshot contained zero Source, Passage, Entity, or Claim nodes and zero reviewed
account links. Graph planning returned `no_entity` for 40 questions and
`unsupported` for 20; none reached a graph query with accepted evidence.

| Output status | Vector | Graph | Hybrid |
| --- | ---: | ---: | ---: |
| Answered | 31 | 0 | 28 |
| Invalid output | 27 | 0 | 28 |
| Insufficient evidence | 2 | 60 | 4 |

Vector used 246,006 input and 12,153 output tokens; Hybrid used 245,926 input
and 11,381 output tokens. Graph made no model calls. These are API usage counts,
not monetary cost. Stage-duration sums, with shared retrieval charged to each
applicable method, were 199.45 s Vector, 0.10 s Graph, and 193.11 s Hybrid; they
are not a concurrent end-to-end wall-clock experiment.

All Vector and Hybrid fused contexts were flagged incomplete because some of
the 20 retrieved candidates were omitted by the shared 12,000-character / 12-item
budget. The dominant invalid-output reason was failure to set
`insufficient_evidence=true` for incomplete context (52 validation messages
across the 55 invalid method responses); the remainder involved evidence labels
or exact support quotes. The responses are retained as generated. The difference
between Vector and Hybrid status counts can arise from the different upstream
status in their prompts and separate model calls, even though this empty graph
added no evidence to Hybrid. A claim of Hybrid superiority would be unsupported.
