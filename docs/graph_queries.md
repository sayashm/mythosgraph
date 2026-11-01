# Controlled graph queries — Task 6.5

`graph/queries.py` exposes only parents, children, siblings, spouses, claims
(all direct assertions for an entity), and claim (one assertion by claim ID).

```bash
uv run python scripts/query_graph.py parents entity:heracles --env-file .env
uv run python scripts/query_graph.py spouses entity:zeus --limit 10
```

Callers supply stable IDs, not free Cypher. Names/aliases must first resolve
through the curated registry; automatic natural-language routing is deferred.
PARENT_OF direction is preserved; spouses and siblings match either endpoint
of the canonical unordered pair. Neither query derives siblings from parents
or transitive relationships. Multi-step traversal is Task 6.6.

Each row contains subject, claim, object, passage and source properties,
including exact evidence, offsets, hashes, attribution when present and review
metadata. Different source assertions remain separate rows; queries do not
collapse alternative genealogies. Account-link retrieval/fusion belongs to
later graph/hybrid work. Empty results mean no matching accepted graph
assertion, not proof that a relationship never existed.

Queries require managed nodes and evidence-path relationships, accepted
explicit claims and matching passage/source hashes. They run via execute_read
with an explicit database and a ten-second transaction timeout. Fixed query
structure, allowlisted query names and parameterized IDs/limits prevent user
input from becoming Cypher. Read routing itself is not a substitute for
server permissions. Limits are integers 1–100, default 25; one extra row
sets the truncated flag. Rows are deterministically ordered by claim ID.
A truncated response is not a complete genealogy; pagination is not yet exposed.

The live regression exercises parent/child direction, both endpoints of
symmetric relations, repeated source assertions, evidence rows, missing IDs,
claim lookup and truncation. All synthetic writes are rolled back. Run with
MYTHOSGRAPH_TEST_NEO4J=1; ordinary tests check rejected query names, IDs and
limits without a database. No real claims have been approved/imported.

Reference: [Neo4j managed transactions and read routing](https://neo4j.com/docs/python-manual/current/transactions/).
