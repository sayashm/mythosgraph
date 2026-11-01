"""Load audited books/editions into Neo4j without approving claims."""

import argparse
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.graph.catalog import import_catalog_transaction, load_catalog
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.constraints import ensure_constraints


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus-root", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args()
    rows = load_catalog(args.corpus_root)
    load_dotenv(args.env_file)
    config = Neo4jConfig.from_environment()
    with connect(config) as driver:
        ensure_constraints(driver, config.database)
        with driver.session(database=config.database) as session:
            print(session.execute_write(import_catalog_transaction, rows))


if __name__ == "__main__":
    main()
