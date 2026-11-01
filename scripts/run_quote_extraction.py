"""Run versioned quote extraction; local records remain unreviewed."""

import argparse
import os
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.extraction.claim_validation import (
    load_claim_schema,
    validate_candidate_record,
)
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.extraction.intermediate_store import (
    IntermediateStore,
    build_extraction_inputs,
    build_run_record,
)
from mythosgraph.extraction.quote_pipeline import (
    load_quote_schema,
    request_quote_extraction,
)
from mythosgraph.ingestion.schema import load_source_manifest
from mythosgraph.processing.chunk_pipeline import load_chunking_inputs

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, default=ROOT)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "data/processed/extraction_v2"
    )
    parser.add_argument("--passage-id", action="append", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    paths, groups = load_chunking_inputs(args.corpus_root)
    passages = {p["passage_id"]: p for group in groups.values() for p in group}
    sources = load_source_manifest(args.corpus_root / "data/sources.json")
    quote_path = ROOT / "schemas/claim_quotes_v2.schema.json"
    candidate_path = ROOT / "schemas/claim_extraction.schema.json"
    registry_path = ROOT / "data/entity_registry.json"
    quote_schema = load_quote_schema(quote_path)
    schema = load_claim_schema(candidate_path)
    registry = load_entity_registry(registry_path)
    store = IntermediateStore(args.output)
    client = None
    for passage_id in dict.fromkeys(args.passage_id):
        passage = passages[passage_id]
        source = sources[passage["source_id"]]
        inputs = build_extraction_inputs(
            model=args.model,
            passage=passage,
            source=source,
            quote_schema_path=quote_path,
            candidate_schema_path=candidate_path,
            registry_path=registry_path,
            source_manifest_path=args.corpus_root / "data/sources.json",
            source_output_path=paths[source.source_id],
        )
        if args.dry_run:
            print("dry-run", passage_id, inputs.input_key)
            continue
        if not args.force and store.latest_run(inputs) is not None:
            print("cached", passage_id)
            continue
        if client is None:
            load_dotenv(args.corpus_root / ".env")
            if not os.getenv("OPENAI_API_KEY"):
                parser.error("OPENAI_API_KEY is missing")
            from openai import OpenAI

            client = OpenAI()
        run = request_quote_extraction(client, args.model, passage, quote_schema)
        candidate = run.anchored.candidate_record if run.anchored else None
        checked = (
            validate_candidate_record(candidate, passage, registry, schema)
            if candidate is not None
            else None
        )
        record = build_run_record(
            inputs, run, checked, recorded_at_utc=datetime.now(UTC).isoformat()
        )
        print("saved", passage_id, store.save_run(record))


if __name__ == "__main__":
    main()
