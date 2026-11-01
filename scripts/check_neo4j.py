"""Check authenticated connectivity without modifying graph data."""

import argparse
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.connection import Neo4jConfig, connect
from neo4j import READ_ACCESS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        with driver.session(
            database=config.database, default_access_mode=READ_ACCESS
        ) as session:
            result = session.run("RETURN 1 AS ok").single()
            if result["ok"] != 1:
                raise RuntimeError("Neo4j connectivity check failed")
    print("Neo4j authenticated connection verified")


if __name__ == "__main__":
    main()
