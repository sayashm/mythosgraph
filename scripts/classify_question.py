"""Print a retrieval intent without calling databases or models."""

import argparse
import json

from mythosgraph.hybrid.routing import classify_question


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    args = parser.parse_args()
    print(
        json.dumps(
            classify_question(args.question).to_record(), ensure_ascii=False, indent=2
        )
    )


if __name__ == "__main__":
    main()
