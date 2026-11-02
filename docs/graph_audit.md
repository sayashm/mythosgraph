# Graph quality audit — Task 6.7

```bash
uv run python scripts/audit_graph.py --corpus-root /path/to/mythosgraph --env-file .env
```

The command audits canonical source files and cleaned passage inputs, then
reads the graph in one transaction with a 30-second timeout. It writes an
ignored `data/processed/graph_audit.json`, prints counts and issues, and exits
nonzero on failure. It never modifies graph data or repairs invalid records.

Checks cover identity/schema/ownership, duplicate IDs and relationships,
duplicate same-passage assertions, invalid relationship types or endpoint
labels, orphan entities/passages/sources, claim endpoint/evidence cardinality,
explicit accepted review checks, allowed predicates, self-relations,
symmetric ordering, source/passage hash consistency, source bindings and exact
canonical subject/object/evidence/attribution spans. Parent cycles are flagged
with an iterative graph walk. Expected uniqueness constraints are verified.

Catalog Source nodes are allowed to stand alone: a locally loaded book does
not require approved claims. Sources without that catalog designation need an
evidence path. Unknown or unmanaged edges touching the four graph labels are
reported. The audit scans all Entity/Claim/Passage/Source nodes, not just those
visible to controlled queries, so malformed nodes cannot hide behind the query
filters. Internal element IDs in diagnostic rows are local troubleshooting
identifiers, not stable claim IDs.

The audit checks stored structural/evidence consistency; it does not prove
that a human performed the recorded review or independently adjudicate the
meaning of every relation. Exact span and hash checking requires the canonical
corpus provided by the CLI. The current MVP scan materializes graph rows in
memory; larger graphs will require paged/server-side auditing.

Local result: six catalog Sources, zero Entity/Claim/Passage nodes, zero
relationships and zero issues. This passes catalog integrity checks but does
not establish extraction coverage or graph-answer quality: no real claim has
yet been approved and imported. The live regression imports synthetic evidence
inside a rolled-back transaction and checks both valid and corrupted states.
Phase 6 infrastructure tasks 6.1–6.7 are implemented; useful family answers
still depend on human-reviewed extraction data.
