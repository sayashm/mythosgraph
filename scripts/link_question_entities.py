"""Link curated aliases in a question without model or database calls."""

import argparse
import hashlib
import json
from pathlib import Path

from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.hybrid.entity_linking import link_question

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    args = parser.parse_args()
    path = ROOT / "data/entity_registry.json"
    result = link_question(args.question, load_entity_registry(path)).to_record()
    result["registry_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
