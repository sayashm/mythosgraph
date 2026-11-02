"""Generate a checked answer from a saved fused context."""

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.hybrid.answer_generation import (
    HybridOpenAIClient,
    build_generation_input,
    generate_answer,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--context-window", type=int, default=32768)
    parser.add_argument("--max-output-tokens", type=int, default=2048)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    fused = json.loads(args.context.read_text(encoding="utf-8"))
    question = fused["question"]
    if args.dry_run:
        prompt, labels, paths = build_generation_input(question, fused)
        print(
            json.dumps(
                {
                    "evidence_units": len(labels),
                    "paths": len(paths),
                    "input_chars": len(prompt),
                    "generation_called": False,
                },
                indent=2,
            )
        )
        return
    # Empty evidence/clarification paths do not need credentials or a model.
    if (
        not fused["units"]
        or fused["upstream_status"].get("graph") == "needs_clarification"
    ):
        result = generate_answer(question, fused)
    else:
        if not args.model:
            parser.error("--model is required for generation")
        load_dotenv(args.env_file)
        llm = HybridOpenAIClient(
            args.model,
            context_window=args.context_window,
            max_output_tokens=args.max_output_tokens,
        )
        result = generate_answer(question, fused, llm)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
