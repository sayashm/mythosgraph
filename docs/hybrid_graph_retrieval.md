# Controlled question-to-graph retrieval — Task 7.3

```bash
uv run python scripts/retrieve_graph.py 'Who are the parents of Hercules?' --dry-run
uv run python scripts/retrieve_graph.py 'Find common ancestors of Hercules and Perseus.' --depth 3
```

The planner composes Task 7.1 routing and Task 7.2 curated linking. It accepts
only complete supported English question shapes, replacing matched mentions
with positional slots before selecting an operation. Actual IDs remain Cypher
parameters in Task 6.5 queries. No model generates or executes Cypher.

Supported examples: "Who are parents of Zeus?", "List children of Zeus",
"Who are siblings of Hera?", "Who was married to Zeus?", "Find ancestors of
Heracles", and "Find common ancestors of Hercules and Perseus". The full
allowlist lives in graph_retrieval.py. Aliases work within these slots.
Unknown trailing names or clauses make a plan unsupported rather than being
silently discarded. Common-ancestor queries require two distinct resolved IDs;
other supported templates require one mention/ID. Ambiguous mentions return
needs_clarification; no recognized entity returns no_entity.

Mother/father/son/daughter-specific questions are not reduced to ungendered
PARENT_OF results. Source-specific qualifiers are not ignored: a question
such as "According to Hesiod ..." is unsupported until source filtering is
implemented. Generic pair relationship discovery, arbitrary paraphrases,
Persian query shapes and multi-intent explanations are also deferred. They
request vector fallback rather than becoming a plausible but different query.
The linker still covers only its small curated seed; the strict full-question
grammar protects these supported templates from partial entity matching.

Ready plans execute one controlled direct query or bounded ancestry operation
in an explicit-database read transaction with ten-second timeout. Result rows
retain exact claim/passage/source evidence; ancestry results remain marked
derived. Limits and depth keep the Task 6.5/6.6 bounds. Retrieval status is
evidence, empty, or graph_unavailable. Query-time Neo4j/driver errors produce a
sanitized error code; connection/configuration errors raised before the API is
called remain the caller's responsibility.

vector_required is true for blocked/unsupported/unclear plans, empty results,
query failures, truncated evidence and hybrid routes. It is a request to the
next retrieval stage; this task does not call Qdrant, fuse context or generate
answers. A plan marked ready is not evidence availability. Current production
Neo4j has catalog sources but no approved family claims, so the live CLI
returns empty evidence with vector_required=true.

Tests cover planner selection, alias identity, unsupported and partial matches,
ambiguity, gender/source qualifier protection, bounded retrieval, query errors
and vector fallback. Live tests project synthetic reviewed parent assertions
in a rolled-back transaction and execute direct parents, ancestry and common
ancestor plans. No real claim approval or model call was made. Task 7.4 adds
vector retrieval; later fusion and answer generation must honor these statuses.

Task 7.7 update: planner 1.1 fetches reviewed account links and complete
counterpart evidence, and accepts two explicit conflict-question templates.
See conflict_presentation.md. Link absence never establishes source agreement.
