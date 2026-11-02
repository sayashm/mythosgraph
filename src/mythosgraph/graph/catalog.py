"""Load audited source metadata independently of claim approval."""

import json

from mythosgraph.ingestion.validation import audit_ingestion_outputs

FIELDS = (
    "title",
    "target_work",
    "author",
    "translator",
    "year",
    "format",
    "language",
    "license_status",
    "redistribution_status",
)


def load_catalog(root):
    audit_ingestion_outputs(root)
    manifest = json.loads((root / "data/sources.json").read_text(encoding="utf-8"))
    return [
        {
            "source_id": s["source_id"],
            "source_sha256": s["sha256"],
            "source_url": s["source_url"],
            "schema_version": "1.0",
            "catalog_loaded": True,
            **{"catalog_" + k: s[k] for k in FIELDS if s.get(k) is not None},
        }
        for s in manifest["sources"]
    ]


def import_catalog_transaction(tx, rows):
    for row in rows:
        existing = tx.run(
            "MATCH (s:Source {source_id: $id}) RETURN s.source_sha256 AS hash",
            id=row["source_id"],
        ).single()
        if existing and existing["hash"] != row["source_sha256"]:
            raise ValueError("Existing source hash differs from catalog")
    tx.run(
        "UNWIND $rows AS row MERGE (s:Source {source_id: row.source_id}) SET s += row",
        rows=rows,
    ).consume()
    actual = [
        r["props"]
        for r in tx.run(
            "MATCH (s:Source) WHERE s.source_id IN $ids RETURN properties(s) AS props",
            ids=[r["source_id"] for r in rows],
        )
    ]
    if len(actual) != len(rows) or any(
        not any(all(p.get(k) == v for k, v in row.items()) for p in actual)
        for row in rows
    ):
        raise ValueError("Catalog reconciliation failed")
    return {"sources": len(actual)}
