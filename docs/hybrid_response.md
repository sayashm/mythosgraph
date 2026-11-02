# Public hybrid response — Task 7.8

Contract: schemas/hybrid_response.schema.json, Draft 2020-12, version 1.0.
The Python API is `hybrid.pipeline.answer_hybrid(question, registry,
vector_retriever, llm, graph_driver, ...)`; its return value is a validated JSON-
serializable object. The CLI wires the existing local services together:

```bash
HF_HUB_OFFLINE=1 uv run python scripts/answer_hybrid.py 'Who are parents of Zeus?' --corpus-root /path/to/mythosgraph --env-file /path/to/neo4j/.env --model gpt-5.4-mini
```

The corpus .env supplies model credentials; --env-file overrides matching
values for the chosen service configuration. Credentials are never returned.
The model choice stays explicit for comparison with the Phase 4 baseline.
Graph connection failure uses vector fallback. Qdrant/corpus/model startup
errors and generation API failures propagate; this Python API does not pretend
that service errors are valid factual answers. Callers own injected clients;
the CLI closes its database/vector resources. A new HTTP server is not part
of this task.

| Section | Meaning |
|---|---|
| Answer | Pipeline-rendered text, status, validation flag, evidence-gap flag, checked statements and limitations |
| Sources | Selected evidence/citation table keyed by E-label; graph source/passage/claim snapshots or vector text and all citation origins; used_in_answer distinguishes cited from other selected evidence |
| Entities | Curated endpoints present in selected graph claims; names are not inferred from vector prose |
| Relationships | Source-scoped claim ID, subject, predicate, object and evidence label; not an unconditional merged genealogy |
| Conflicts | Deterministically presented reviewed links with both accounts, evidence/citations and review metadata |
| Retrieval | Route/linking metadata, upstream states, omissions, completeness, derived paths and reviewed-conflict scope |
| Generation | Model/prompt versions, hashes, token usage/budget and validation diagnostics; no raw model output |

The assembler rebuilds answer text from checked statements and labels, verifies
that the generation context hash matches fusion, and rechecks the generation
schema/quote/path/conflict rules. Public validation checks the response shape,
unique citation labels, relationship/entity/citation references, conflict
account references, derived-path evidence references and answer-state
consistency. Invalid model text is withheld while source evidence and reviewed
conflicts remain available. Nested metadata snapshots permit source/edition
extensions; the core sections and relationship shapes are controlled.

Sources contains all selected evidence, not every book in the database and not
only citations used in prose. Each vector entry may retain multiple edition
origins for one exact text. Vector-only answers can legitimately have empty
Entities and Relationships. Query mentions and unresolved candidates are in
Retrieval.entity_linking, separately from graph-backed entities. No text is
promoted to an accepted graph Claim by answering.

No available evidence produces insufficient_evidence with empty citation and
relationship arrays, without calling a model. Partial answers can have status
answered while insufficient_evidence=true and limitations explain the gap.
An invalid generation has status invalid_output, valid=false and text=null.
A missing graph driver is reported graph_unavailable and triggers vector
fallback; incomplete retrieval forces the conservative evidence-gap flag.
An empty conflicts array never proves agreement across sources.

For offline records:

```bash
uv run python scripts/format_hybrid_response.py --context fused.json --generation generated.json
```

The tracked schemas/examples/hybrid_empty_response.json demonstrates a no-
evidence response. The schema paths assume a repository checkout, as do earlier
extraction schemas. Tests exercise final assembly, reference failures,
context/question binding, conflict accounts, invalid-answer withholding,
vector fallback and no-model empty responses. A live Neo4j/Qdrant integration
smoke uses a fake answering model; it checks the transport/citation/contract
path, not semantic quality. Exact citations do not prove entailment; generation
records retain semantic_review_required and Phase 8 must evaluate faithfulness.
No paid model calls or new claim approvals are required to validate this task.

Tasks 7.1–7.8 now provide a question-to-response Python path. Useful graph
answers still require real human-reviewed claims; the production database
currently contains the six source catalog editions with no approved family
assertions. Phase 8 evaluation must distinguish that data gap from functional
infrastructure checks.
