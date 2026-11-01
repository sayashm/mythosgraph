"""Task 4.8: run the answer pilot over data/eval/pilot_questions.json.

Answers every question once (retrieval from Qdrant, OpenAI answer, checked
citations) and writes one JSON line per answer to data/answers/pilot/:

    docker compose up -d qdrant
    HF_HUB_OFFLINE=1 uv run python scripts/run_pilot.py --model gpt-5.4-mini
"""

import argparse
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from mythosgraph.generation.answer import OpenAIClient
from mythosgraph.generation.pipeline import GroundedAnswerer
from mythosgraph.ingestion.validation import sha256_file
from mythosgraph.retrieval.qdrant_store import DEFAULT_QDRANT_URL

ROOT = Path(__file__).resolve().parents[1]
PILOT_SET_PATH = "data/eval/pilot_questions.json"
PILOT_SET_VERSION = "1.0"
RUN_DIRECTORY = ROOT / "data/answers/pilot"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--prices", type=float, nargs=2, metavar=("INPUT", "OUTPUT"))
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL)
    args = parser.parse_args()

    pilot = json.loads((ROOT / PILOT_SET_PATH).read_text(encoding="utf-8"))
    if pilot["pilot_set_version"] != PILOT_SET_VERSION:
        raise ValueError(f"Pilot set version must be {PILOT_SET_VERSION}")

    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")  # loads the key into this process only
    llm = OpenAIClient(args.model)
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    run_path = RUN_DIRECTORY / f"pilot_{run_id}.jsonl"
    run_path.parent.mkdir(parents=True, exist_ok=True)
    answerer = GroundedAnswerer(ROOT, args.url, args.device)
    records = []

    try:
        for question in pilot["questions"]:
            record = answerer.answer(
                question["question"],
                llm,
                prices_per_million=tuple(args.prices) if args.prices else None,
            )
            record.update(
                run_id=run_id,
                pilot_set_version=pilot["pilot_set_version"],
                pilot_set_sha256=sha256_file(ROOT / PILOT_SET_PATH),
                question_id=question["question_id"],
                category=question["category"],
            )
            records.append(record)
            with run_path.open("a", encoding="utf-8") as run_file:
                run_file.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(
                f"{question['question_id']} valid={record['valid']} "
                f"insufficient={record['insufficient_evidence']} "
                f"cited={[c['label'] for c in record['citations']]} "
                f"{record['seconds']} s"
            )
    finally:
        answerer.close()

    usage = Counter()
    for record in records:
        usage.update(record["usage"])
    print(
        f"{len(records)} answers, {sum(r['valid'] for r in records)} valid; "
        f"tokens in {usage['input_tokens']}, out {usage['output_tokens']}; "
        f"{sum(r['seconds'] for r in records):.1f} s of model time"
    )
    print(f"Saved {run_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
