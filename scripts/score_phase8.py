"""Score frozen Phase 8 baseline retrieval and operational metrics."""

import argparse
import json
from pathlib import Path

from mythosgraph.evaluation.phase8_metrics import score_run

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run-dir", type=Path, default=ROOT / "data/answers/phase8/20261102_task83"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "data/benchmarks/phase8/metrics_v1.json",
    )
    args = parser.parse_args()
    result = score_run(ROOT, args.run_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
