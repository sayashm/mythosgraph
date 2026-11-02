"""Reconcile a complete reviewed ledger with the active Neo4j graph."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.extraction.claim_validation import load_claim_schema
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.extraction.intermediate_store import IntermediateStore
from mythosgraph.extraction.provenance import review_candidate
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.importer import import_ledger
from mythosgraph.graph.schema import project_ledger
from mythosgraph.ingestion.schema import load_source_manifest
from mythosgraph.processing.chunk_pipeline import load_chunking_inputs

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--corpus-root", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.store.is_dir():
        parser.error("Store directory does not exist")
    ledger = IntermediateStore(args.store).load_ledger()
    registry = load_entity_registry(ROOT / "data/entity_registry.json")
    schema = load_claim_schema(ROOT / "schemas/claim_extraction.schema.json")
    _, groups = load_chunking_inputs(args.corpus_root)
    passages = {p["passage_id"]: p for group in groups.values() for p in group}
    sources = load_source_manifest(args.corpus_root / "data/sources.json")
    for assertion in ledger.accepted_claims():
        p = assertion.provenance
        claim = {
            "subject": {
                **asdict(assertion.subject_mention),
                "entity_type": assertion.subject_type,
            },
            "object": {
                **asdict(assertion.object_mention),
                "entity_type": assertion.object_type,
            },
            "predicate": assertion.predicate,
            "basis": assertion.basis,
            "evidence": asdict(p.evidence),
        }
        if p.attribution:
            claim["attribution"] = asdict(p.attribution)
        payload = {
            "schema_version": "1.0",
            "passage_id": p.passage_id,
            "passage_text_sha256": p.passage_text_sha256,
            "claims": [claim],
        }
        rebound = review_candidate(
            payload,
            0,
            passages[p.passage_id],
            sources[p.source_id],
            registry,
            schema,
            ledger.reviews[assertion.claim_id][-1],
        )
        if rebound.assertion != assertion:
            raise ValueError("Stored assertion differs from current audited corpus")
    if args.dry_run:
        graph = project_ledger(ledger, registry)
        print(
            json.dumps(
                {
                    "nodes": {k: len(v) for k, v in graph["nodes"].items()},
                    "relationships": len(graph["relationships"]),
                }
            )
        )
        return
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        print(
            json.dumps(
                import_ledger(driver, ledger, registry, config.database), indent=2
            )
        )


if __name__ == "__main__":
    main()
