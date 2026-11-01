# Bounded ancestry — Task 6.6

```bash
uv run python scripts/traverse_graph.py entity:heracles --depth 3
uv run python scripts/traverse_graph.py entity:heracles --common-with entity:hebe --depth 3
```

Traversal follows only accepted explicit PARENT_OF claims from the controlled
parent query. It walks upward from child to parent using breadth-first search.
Each returned path contains entity IDs in child-to-ancestor order and full
subject/claim/object/passage/source evidence rows for every step. A generation
is one parent assertion, not the two physical relationships through Claim.

Depth is an integer 1–6 (default 3); result limit is 1–100 (default 25).
At most 100 distinct entity neighborhoods are fetched per ancestor search,
with at most 100 parent assertions per neighborhood. Paths cannot revisit an
entity. Parallel source assertions remain distinct paths. Common-ancestor
search intersects up to 100 evidence paths from each subject, returning
paired supporting paths; it includes direct and distant ancestors, not only
the nearest one. The subject itself is excluded from its own ancestor set.

All database reads in one public traversal call share a read transaction with
a ten-second timeout. Query data is parameterized and the target database is
explicit. Limits and expansion budgets set `truncated` when results were
omitted. Depth is always reported: even an untruncated answer describes only
the requested depth, not all possible ancestry. Two common-ancestor searches
use at most 200 distinct neighborhood reads in total.

Results are marked `derived: true`. A multi-source path is a computational
composition of source assertions; incompatible accounts may appear in that
composition. It does not assert that one author supplies the whole genealogy,
and no new Claim is persisted. Human-reviewed conflict links and path
compatibility will need consideration during Hybrid context fusion. Cycles
are skipped rather than silently converted into self ancestry; Task 6.7 is
responsible for diagnosing graph quality problems.

Tests cover depth limits, cycle avoidance, parallel assertions, truncation,
expansion budget and paired common-ancestor paths. The live Neo4j test uses
synthetic two-generation assertions and rolls the transaction back. No real
claim was approved for this task.
