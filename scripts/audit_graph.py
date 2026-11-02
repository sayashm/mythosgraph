"""Audit graph structure and exact canonical evidence without mutation."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.audit import audit_graph
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.ingestion.schema import load_source_manifest
from mythosgraph.processing.chunk_pipeline import load_chunking_inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument(
        "--output", type=Path, default=Path("data/processed/graph_audit.json")
    )
    args = parser.parse_args()
    _, groups = load_chunking_inputs(args.corpus_root)
    passages = {p["passage_id"]: p for group in groups.values() for p in group}
    sources = load_source_manifest(args.corpus_root / "data/sources.json")
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        report = audit_graph(driver, config.database, passages, sources)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)


if __name__ == "__main__":
    main()
