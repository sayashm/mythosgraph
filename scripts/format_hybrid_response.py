"""Validate and format saved fusion/generation records as the public contract."""

import argparse
import json
from pathlib import Path

from mythosgraph.hybrid.response import build_response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--generation", type=Path, required=True)
    args = parser.parse_args()
    fused = json.loads(args.context.read_text(encoding="utf-8"))
    generated = json.loads(args.generation.read_text(encoding="utf-8"))
    print(
        json.dumps(
            build_response(fused["question"], fused, generated),
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
