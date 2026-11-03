"""Produce the frozen Phase 8 per-response error log and aggregate triage."""

import argparse
import json
from pathlib import Path

from mythosgraph.evaluation.phase8_errors import analyze_run

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-dir", type=Path, default=ROOT / "data/answers/phase8/20261102_task83"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data/benchmarks/phase8/error_analysis_v1.json",
    )
    args = parser.parse_args()
    result = analyze_run(ROOT, args.run_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "summary",
                    "graph_plan_statuses",
                    "graph_plan_reasons",
                    "model_invalid_json_count",
                )
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
