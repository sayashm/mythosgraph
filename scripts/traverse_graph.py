"""Explore bounded ancestry with complete claim evidence per step."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.traversal import ancestors, common_ancestors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entity_id")
    parser.add_argument("--common-with")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        options = {
            "depth": args.depth,
            "limit": args.limit,
            "database": config.database,
        }
        result = (
            common_ancestors(driver, args.entity_id, args.common_with, **options)
            if args.common_with
            else ancestors(driver, args.entity_id, **options)
        )
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
