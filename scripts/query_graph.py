"""Run an allowlisted evidence graph query."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.queries import TEMPLATES, query_graph


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", choices=sorted(TEMPLATES))
    parser.add_argument("identifier")
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        print(
            json.dumps(
                query_graph(
                    driver,
                    args.query,
                    args.identifier,
                    limit=args.limit,
                    database=config.database,
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
