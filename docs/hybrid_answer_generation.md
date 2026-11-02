# Evidence-only generation — Task 7.6

```bash
uv run python scripts/generate_hybrid_answer.py --context fused.json --dry-run
uv run python scripts/generate_hybrid_answer.py --context fused.json --model gpt-5.4-mini --env-file /path/to/.env
```

The model is explicit; use the same answering model as the Phase 4 baseline
for later fair retrieval comparisons. This task does not modify that baseline.
The CLI consumes saved Task 7.5 fusion output, checks question binding and
rendered-context consistency, and assigns deterministic E1/E2 labels to units.
Each label retains the complete claim evidence row or vector text with all
citation origins. Path steps become explicit lists of supporting labels.

Prompt hybrid-answer-1.0 treats questions, source quotes and metadata as data,
forbids external mythology knowledge, preserves attribution and divergent
accounts, and distinguishes source statements from derived ancestry paths.
The internal generation schema requires statements, insufficient_evidence and
limitations. Every statement has evidence labels and exact support quotes;
application code adds citation brackets after validation. Limitations are
uncited and must describe only retrieval/evidence gaps. Empty evidence or
unresolved entity ambiguity returns a deterministic gap/clarification response
without a model call. Incomplete context requires insufficient_evidence=true.

Local Draft 2020-12 validation checks the full output contract. Unknown labels,
blank statements, duplicated labels, invented support quotes, inline citation
brackets, and incomplete derived-path support fail. The displayed answer is
withheld on invalid, refused or incomplete model output; raw output and errors
remain available for diagnostics. Citation rows retain source identity and
quotes; generated prose is never promoted to an accepted graph Claim.

The client uses Responses strict JSON schema and store=false. Before generation
it sends the exact model/instructions/input/schema to responses.input_tokens.count.
Generation proceeds only when counted input + reserved output + safety margin
fits the configured context window. Defaults are an application budget of
32,768 tokens, output reserve/cap 2,048 and safety margin 512. These defaults
are not a discovery of the selected model's capabilities: configure a window
no larger than the actual model supports. Server-side truncation is disabled;
over-budget input is rejected rather than silently dropping evidence. Refusal,
output-token exhaustion and incomplete responses are withheld. API/connection
errors propagate to the caller; there is no automatic paid retry policy here.
The dry run performs neither token-count nor generation API calls.

Records retain requested/returned model, response ID/status, counted and used
tokens, token budget, prompt version, context/schema hashes, validated
statements and citation mappings. The response is an internal generation
record; Task 7.8 defines the final public response contract. Task 7.7 adds
explicit reviewed-conflict presentation.

Exact quote and label checks prove referential integrity, not semantic
entailment. A model can still cite a real quote for an unsupported proposition;
limitations can also contain inappropriate prose. Records explicitly flag
semantic_review_required. No independent meaning-level verifier is claimed.
Evaluate faithfulness and coverage with reviewed examples in Phase 8.
Tests use fake model/SDK responses for successes, partial/empty answers,
refusals/incomplete output, bad JSON/schema, citation/quote/path errors and
preflight token-budget rejection. No new paid model call was made in this task.

References: [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses)
and [model-specific input-token counting](https://developers.openai.com/api/docs/guides/token-counting).

Task 7.7 update: prompt hybrid-answer-1.1 now includes reviewed conflict pairs
and deterministic account-by-account presentation. See conflict_presentation.md.
