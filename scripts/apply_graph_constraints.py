"""Apply and verify evidence-graph identity constraints."""

import argparse
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.constraints import ensure_constraints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        names = ensure_constraints(driver, config.database)
    print("Verified constraints: " + ", ".join(names))


if __name__ == "__main__":
    main()
