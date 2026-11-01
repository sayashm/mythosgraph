# Reviewed graph import — Task 6.4

`import_graph.py` consumes a **complete** IntermediateStore review ledger.
Use one designated store and one importer at a time for this database.
A partial store is not an incremental patch: assertions absent from its
accepted view are removed from the application-managed graph.

```bash
uv run python scripts/import_graph.py --store data/processed/extraction_v2 --corpus-root /path/to/corpus --env-file .env --dry-run
```

Remove `--dry-run` to reconcile. The store directory must exist. The command
audits the source/cleaned-passage chain, binds every accepted assertion back
to the current passage, source hash and curated registry, and checks the
assertion content ID. Unreviewed model proposals are never imported.
Task 6.3 constraints must already exist.

One transaction writes the accepted snapshot, removes obsolete managed
relationships/nodes, and compares all node identities/properties and exact
relationship rows with the projection. A mismatch or evidence revision
collision rolls back the transaction. Query structure uses fixed labels and
relationship types; values are parameters. Existing unmanaged node identity
collisions or unmanaged relationships touching managed nodes fail rather than
being adopted or deleted. No full-database deletion is performed.

Repeated import has the same node and relationship rows/counts. Managed
relationships are recreated within the atomic transaction, so internal Neo4j
relationship IDs are not stable; consumers should use claim IDs and evidence
paths. Later rejection removes its active claim and unused evidence nodes;
review history stays in the intermediate store. Corpus revision conflicts
require explicit migration rather than overwriting source evidence.

The live regression uses synthetic assertions in a rolled-back transaction:
2 Entity, 1 Claim, 1 Passage, 1 Source and 4 relationships on both imports;
rejection reconciles to zero; unmanaged identity collision fails. Enable it
with MYTHOSGRAPH_TEST_NEO4J=1. The real pilot still has zero human-approved
claims; no real claims were promoted for this task. The implementation targets
the current small MVP ledger and reconciles it in one transaction; larger
imports will need a separately designed staging/batching strategy.
