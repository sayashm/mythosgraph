# Source catalog in Neo4j

The source catalog is loaded independently from approved family claims:

```bash
uv run python scripts/import_source_catalog.py --corpus-root /path/to/corpus --env-file .env
```

The command audits local source files and ingestion outputs, then upserts the
six source editions by source_id with bibliographic fields prefixed catalog_.
It rejects changed source hashes and reconciles the resulting rows. Repeating
it produces no duplicate sources. Catalog presence means the source file has
been ingested locally; it does not mean its family claims have been approved.

```cypher
MATCH (book:Source)
RETURN book.catalog_title AS title, book.catalog_author AS author,
       book.catalog_translator AS translator, book.catalog_year AS year,
       book.catalog_format AS format, book.source_id AS source_id
ORDER BY title, format;
```

For a graphical display, use `MATCH (book:Source) RETURN book` and select
catalog_title as the Source caption in Neo4j Browser's styling controls.

Claim imports adopt matching catalog sources and preserve bibliographic
metadata. When a source has no remaining approved claims, its catalog node
remains visible. This follow-up loads source metadata only; passage and claim
nodes continue to follow the evidence-backed claim import.
