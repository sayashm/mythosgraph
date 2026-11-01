# Identity constraints — Task 6.3

Run `uv run python scripts/apply_graph_constraints.py --env-file .env`.
The script uses the authenticated connection from Task 6.1 and targets
NEO4J_DATABASE explicitly. It creates named uniqueness constraints for
Entity.entity_id, Claim.claim_id, Passage.passage_id and Source.source_id.
Source identity is included because it is the final node on every evidence path.

DDL uses IF NOT EXISTS and is safe to repeat. The script inspects constraint
semantics after creation, accepting equivalent constraints under other names.
It rejects collisions where a reserved constraint name refers to another
label/property/type. Existing duplicate data causes Neo4j to reject creation;
the script does not delete or repair data. Individual DDL operations commit
separately, so a failed run may leave a valid subset; repair the underlying
problem and rerun. No graph nodes or relationships are imported.

These Community-compatible uniqueness constraints do not require properties
to exist. Nonblank ID requirements remain in projection/import validation;
cardinality, evidence and orphan checks belong to Task 6.7. No uniqueness rule
is placed on family pairs, so conflicting source assertions remain separate.

Local validation applied the constraints twice and checked their definitions.
A duplicate creation attempt for each label was rejected inside a rolled-back
transaction; no test nodes were retained.

Reference: [Neo4j 5 constraint creation](https://neo4j.com/docs/cypher-manual/5/constraints/create-constraints/).
