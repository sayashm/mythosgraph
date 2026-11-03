# Phase 8 local/cloud extraction comparison — Task 8.6

Task 8.5 found that the answer baseline had no approved graph claims. This
experiment isolates the upstream family-claim extraction step; it does not
rerun retrieval, graph planning, or answer generation.

## Frozen sample and method

The comparison uses the 100 passages in
`data/eval/phase8_extraction_100_v1.json` (SHA-256
`41f148ed1bc4d1aac14ad55fc7af76fc22a8230f5c926c64db0dd529f7105493`).
The manifest was written **before either model's output was inspected**. It
includes all ten prelabelled Task 5.5 pilot passages, then selects the remaining
passages by a stable SHA-256 rank within each of six audited sources. Footnotes
and passages outside 120–1800 characters are excluded. Source quotas are
17, 17, 17, 17, 16, and 16. Each record binds its canonical passage ID and
text SHA-256; the manifest binds all six source-output hashes and the pilot
manifest hash. `scripts/phase8_extraction_manifest.py` verifies the selection
against the audited local corpus.

Both models receive the exact same Task 5.8 quote-only v2.0 system prompt, the
same passage JSON, and the same quote JSON schema as text. Both have a 4,000
output-token cap. Local decoding is greedy (temperature zero); the cloud call
sets reasoning effort `none` and uses the API's default sampling settings.
The cloud API additionally enforces that schema with
strict Structured Outputs. The local MLX generator has no equivalent schema
constrained decoding in this run, so **JSON/schema validity is partly a
decoding-interface comparison**, not solely a model-capability comparison.
Both raw outputs are parsed, checked against the same local schema, anchored
with the same exact-substring rules, then passed through the same Task 5.7
mechanical candidate validator. No candidate is accepted as a true relation
or imported into Neo4j by this benchmark.

An initial 1,000-token trial reached the cap on seven cloud passages and
produced incomplete JSON there. It was superseded before scoring. Its ignored
local files are kept separately as `extraction_100_v1_cap1000_trial`; all
numbers below refer only to the fresh 4,000-token run.

| Setup | Local | Cloud |
| --- | --- | --- |
| Model | `mlx-community/Qwen3-1.7B-4bit` | `gpt-6-luna` |
| Revision / API | `3b1b1768f8f8cf8351c712464f906e86c2b8269e` | Responses API, `store=false` |
| Runtime | MLX-LM 0.32.2, MLX 0.32.4 | OpenAI Python SDK |
| Device | MacBookAir10,1, Apple Silicon, 8 GiB unified memory | Remote API |
| Output contract | Free generation; local schema validation | Strict JSON Schema API format plus local validation |

The pinned local model is a 4-bit MLX conversion of Qwen3-1.7B
([model card](https://huggingface.co/mlx-community/Qwen3-1.7B-4bit)); the
downloaded `model.safetensors` SHA-256 is
`0e86d9677e519323849eac1bc272caae88567a481ff188c431f70be543d9995f`.
MLX-LM's [Python API](https://github.com/ml-explore/mlx-lm) supplies generation
and greedy sampling. Cloud cost uses the [OpenAI standard, short-context list
rates](https://platform.openai.com/pricing) checked on 2026-11-03:
$0.10 per million input tokens and $0.50 per million output tokens. It is an
estimate, not a bill, and treats all input tokens at the full rate.

## Results

The paired run contains 100 completed local requests and 100 cloud API
requests. The cloud response for `hesiod_theogony_heumann_2021_pdf:page:16`
reached the 4,000-token cap and has incomplete JSON. No other response hit
that status. The ignored summary is
`data/benchmarks/phase8/extraction_100_v1/summary.json` (SHA-256
`3c77a99e169e3b031af967bfd41a2000ead15e8a208425a22bda208e91e08a08`).
The local and cloud raw-record run digests are
`153b6c96d925b40fee85120f94ee41336b7496ea70e2011b06644903d1700a9e`
and `a23178e9413e6c40da95af219f31225da18c212fba9307e8ac388e7d6d5e8d6d`.
The summary also binds the quote schema, candidate schema, and entity registry
hashes. All 200 evaluations were rechecked from their raw outputs after adding
these bindings, without new model calls.

| Measure, all 100 passages | Local | Cloud |
| --- | ---: | ---: |
| JSON valid | 100 | 99 |
| Quote schema valid | 98 | 99 |
| Valid empty claim lists | 96 | 42 |
| Proposed claims | 24 | 340 |
| Fully anchored claims | 0 | 238 |
| Anchored claims reaching semantic review | 0 | 12 |
| Anchored claims blocked mechanically | 0 | 226 |
| Median per-passage latency | 3.149 s | 2.171 s |
| Sum of per-passage latency | 413.365 s | 353.774 s |
| Estimated API list-price cost | — | $0.024606 |

The local model gave a schema-valid empty list on 96 passages. Its two
schema-invalid outputs used forbidden predicates `CHILD_OF` or `DEATH_OF`;
its schema-valid nonempty outputs had no fully anchorable claim. The cloud
model had 95 ambiguous-quote issues and 8 absent-quote issues among proposals
rejected at anchoring. Those are issue counts: one proposal can have multiple
issues. Of its 226 mechanically blocked anchored claims, 222 had an unknown
object name and 193 had an unknown subject name under the current curated
registry; these reasons overlap. The small registry is a major bottleneck
after cloud extraction, separate from the model's quote behavior.

The ten pilot passages contain 22 prewritten gold triples. Strict surface
triple agreement on **anchored output only** was:

| Pilot measure | Local | Cloud |
| --- | ---: | ---: |
| Matched gold triples | 0 | 13 |
| Unmatched output triples | 0 | 3 |
| Missed gold triples | 22 | 9 |
| Strict precision | undefined (no anchored output) | 13/16 = 0.8125 |
| Strict recall | 0/22 = 0 | 13/22 = 0.5909 |

For example, on Theogony line 950 the cloud model returned all four
prelabelled parent/spouse triples with anchorable quotes; all four reached
semantic review. The local model proposed three triples there, but none
anchored: its attribution string was absent from the passage and another
endpoint quote was ambiguous. The raw local proposals also mismatched the
gold relation direction or endpoint, illustrating that schema validity alone
would overstate extraction quality.

On this fixed sample and current quote prompt, the 1.7B local model did not
yield usable anchored claims. The cloud model produced substantially more
recoverable evidence, but its 12 mechanically clean candidates still need
human semantic review. This supports keeping the cloud path for the MVP
extraction workflow and treating the small local model as an experiment.

## Interpretation boundaries

* A **proposal** is a claim object emitted by the model, including one in an
  invalid schema response. An **anchored** proposal has exact evidence,
  endpoint, and attribution quotes.
  **Review required** means it survived mechanical checks and still needs
  human semantic review. **Blocked** means it failed those checks. Neither
  anchoring nor validation proves semantic correctness. The conservative
  entity registry can block a semantically correct proposal whose name is
  unresolved; a blocked count is not a false-positive count.
* The ten pilot passages have prewritten single-annotator relation labels.
  Strict triple agreement compares normalized surface names and predicates,
  normalizing symmetric endpoints. It does not score attribution, evidence
  quality, or aliases beyond case/whitespace normalization. The other 90
  passages have no relation gold. No all-100 semantic precision or recall is
  claimed. The six source editions also contain related material, so the
  passages are not statistically independent.
* Latency is per-request wall time, excludes local model download/load and
  provider setup, and was measured while the two runs overlapped on the same
  machine. Token counts use different tokenizers and are not directly
  comparable. Local electricity and hardware cost were not measured.

## Reproduce

On Apple Silicon, install the optional benchmark runtime with
`uv pip install --python .venv/bin/python mlx-lm==0.32.2`. Cache the pinned
model revision with:

```sh
uv run python -c 'from huggingface_hub import snapshot_download; snapshot_download("mlx-community/Qwen3-1.7B-4bit", revision="3b1b1768f8f8cf8351c712464f906e86c2b8269e")'
```

Then run:

```sh
uv run python scripts/phase8_extraction_manifest.py
uv run python scripts/compare_local_cloud_extraction.py --provider local
uv run python scripts/compare_local_cloud_extraction.py --provider cloud
uv run python scripts/compare_local_cloud_extraction.py --summarize
```

The cloud run requires `OPENAI_API_KEY` in the environment or local `.env`.
Each completed passage writes a resumable JSON record under ignored
`data/benchmarks/phase8/extraction_100_v1/`; the summary and raw outputs stay
local. The runner rejects cached records with a different passage, manifest,
prompt, quote schema, candidate schema, entity registry, or output-token cap.
