"""Create separate blind and candidate packets for independent human review."""

from pathlib import Path

from mythosgraph.evaluation.phase8_review import render_review_packets

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    blind, candidate = render_review_packets(ROOT)
    print(f"Blind review form: {blind}")
    print(f"Candidate evidence packet: {candidate}")
    print("Both files are local only; no labels have been human-reviewed.")


if __name__ == "__main__":
    main()
