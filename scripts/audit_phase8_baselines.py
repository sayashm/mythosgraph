"""Verify completeness and summarize an unscored Phase 8 baseline run."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from mythosgraph.evaluation.phase8_baselines import METHODS
from mythosgraph.evaluation.phase8_ground_truth import GROUND_TRUTH_PATH
from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH, load_question_set
from mythosgraph.hybrid.response import validate_response

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(run_dir: Path) -> dict:
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["question_set_sha256"] != digest(ROOT / QUESTION_SET_PATH):
        raise ValueError("Run refers to a different question set")
    for key, path in (
        ("ground_truth_sha256", ROOT / GROUND_TRUTH_PATH),
        ("source_manifest_sha256", ROOT / "data/sources.json"),
        ("entity_registry_sha256", ROOT / "data/entity_registry.json"),
    ):
        if manifest[key] != digest(path):
            raise ValueError(f"Run refers to a different {key}")
    questions, _ = load_question_set(ROOT)
    statuses = {method: Counter() for method in METHODS}
    usage = {method: Counter() for method in METHODS}
    seconds = defaultdict(float)
    vector_candidates = Counter()
    for item in questions["questions"]:
        path = run_dir / f"{item['question_id']}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        if (
            record["question"] != item["question"]
            or record["category"] != item["category"]
            or set(record["results"]) != set(METHODS)
        ):
            raise ValueError(f"Mismatched question record: {path}")
        for method in METHODS:
            result = record["results"][method]
            response = result["response"]
            validate_response(response)
            if result["method"] != method or response["question"] != item["question"]:
                raise ValueError(f"Mismatched method response: {path}")
            statuses[method][response["Answer"]["status"]] += 1
            usage[method].update(response["Generation"].get("usage", {}))
            seconds[method] += result["seconds"]["total"]
            vector_candidates[method] += len(result["candidate_evidence"]["vector"])
            if method == "vector" and result["candidate_evidence"]["graph"] is not None:
                raise ValueError(f"Graph leaked into Vector: {path}")
            if method == "graph" and result["candidate_evidence"]["vector"]:
                raise ValueError(f"Vector leaked into Graph: {path}")
    actual = {p.stem for p in run_dir.glob("*.json") if p.name != "manifest.json"}
    expected = {item["question_id"] for item in questions["questions"]}
    if actual != expected:
        raise ValueError("Run has missing or extra question records")
    files = sorted(run_dir.glob("*.json"), key=lambda path: path.name)
    run_sha256 = hashlib.sha256(
        "".join(f"{path.name}:{digest(path)}\n" for path in files).encode("ascii")
    ).hexdigest()
    return {
        "questions": len(expected),
        "run_sha256": run_sha256,
        "statuses": {method: dict(statuses[method]) for method in METHODS},
        "usage": {method: dict(usage[method]) for method in METHODS},
        "total_seconds_by_method": dict(seconds),
        "vector_candidates_by_method": dict(vector_candidates),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.run_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
