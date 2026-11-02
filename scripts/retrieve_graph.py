"""Plan or retrieve graph evidence using fixed question templates."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.hybrid.graph_retrieval import plan_graph_question, retrieve_graph

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    registry = load_entity_registry(ROOT / "data/entity_registry.json")
    options = {"depth": args.depth, "limit": args.limit}
    plan = plan_graph_question(args.question, registry, **options)
    if args.dry_run:
        result = plan.to_record()
    elif plan.status != "ready":
        result = retrieve_graph(args.question, registry, **options)
    else:
        load_dotenv(args.env_file)
        config = Neo4jConfig.from_environment()
        with connect(config) as driver:
            result = retrieve_graph(
                args.question, registry, driver, database=config.database, **options
            )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
