"""Task 4.1 embedding benchmark.

Each model/device pair runs in its own process so peak memory is per model.
EmbeddingGemma needs the optional dependency group:

    HF_HUB_OFFLINE=1 uv run --group benchmark python scripts/benchmark_embeddings.py
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from mythosgraph.embeddings.benchmark import (
    run_bm25_baseline,
    run_model_benchmark,
    token_length_stats,
)
from mythosgraph.embeddings.models import CANDIDATES
from mythosgraph.evaluation.retrieval_eval import (
    QUERY_SET_PATH,
    load_query_set,
    paired_bootstrap,
)
from mythosgraph.ingestion.validation import sha256_file
from mythosgraph.processing.chunk_pipeline import (
    MANIFEST_PATH,
    load_corpus_chunks,
    write_json,
)

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIRECTORY = ROOT / "data/benchmarks/embedding_benchmark"
REPORT_KEYS = ("hit@1", "hit@5", "hit@10", "mrr@10", "ndcg@10", "label_recall@10")


def run_path(model_key: str, device: str) -> Path:
    return OUTPUT_DIRECTORY / "runs" / f"{model_key}__{device}.json"


def worker(model_key: str, device: str, batch_size: int) -> None:
    result = run_model_benchmark(ROOT, CANDIDATES[model_key], device, batch_size)
    write_json(run_path(model_key, device), result)


def by_label_source(run: dict, query_set: dict) -> dict[str, dict[str, float]]:
    """Strict MRR@10 and hit@5 per labelled work."""
    groups: dict[str, list[dict]] = {}

    for query in query_set["queries"]:
        source_id = query["relevant_passage_ids"][0].split(":", 1)[0]
        metrics = run["retrieval"]["strict"]["per_query"][query["query_id"]]
        groups.setdefault(source_id, []).append(metrics)

    return {
        source_id: {
            "queries": len(rows),
            "mrr@10": round(sum(row["mrr@10"] for row in rows) / len(rows), 4),
            "hit@5": round(sum(row["hit@5"] for row in rows) / len(rows), 4),
        }
        for source_id, rows in groups.items()
    }


def summary_row(name: str, run: dict, query_set: dict) -> dict:
    strict = run["retrieval"]["strict"]["aggregate"]
    with_notes = run["retrieval"]["with_notes"]["aggregate"]
    row = {
        "name": name,
        **{key: strict[key] for key in REPORT_KEYS},
        "with_notes_mrr@10": with_notes["mrr@10"],
        "with_notes_hit@5": with_notes["hit@5"],
        "by_label_source": by_label_source(run, query_set),
    }

    if run["method"] == "embedding":
        row.update(
            dimension=run["dimension"],
            parameters=run["parameters"],
            weights_dtype=run["weights_dtype"],
            **run["timing"],
            **run["memory"],
        )

    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", nargs="*", default=list(CANDIDATES))
    parser.add_argument("--devices", nargs="+", default=["mps"])
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--worker", nargs=2, metavar=("MODEL", "DEVICE"))
    args = parser.parse_args()

    if args.worker:
        worker(*args.worker, args.batch_size)
        return

    for model_key in args.models:
        for device in args.devices:
            print(f"Running {model_key} on {device} ...", flush=True)
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    "--worker",
                    model_key,
                    device,
                    "--batch-size",
                    str(args.batch_size),
                ],
                check=True,
            )

    query_set = load_query_set(ROOT / QUERY_SET_PATH)
    bm25 = run_bm25_baseline(ROOT)
    runs = {"bm25": bm25}
    run_files = sorted((OUTPUT_DIRECTORY / "runs").glob("*.json"))

    for file_path in run_files:
        runs[file_path.stem] = json.loads(file_path.read_text(encoding="utf-8"))

    rows = [summary_row(name, run, query_set) for name, run in runs.items()]
    best = max(rows, key=lambda row: row["mrr@10"])["name"]
    comparisons = {
        f"{best} - {name}": paired_bootstrap(
            runs[best]["retrieval"]["strict"]["per_query"],
            run["retrieval"]["strict"]["per_query"],
        )
        for name, run in runs.items()
        if name != best
    }

    texts = [chunk["text"] for chunk in load_corpus_chunks(ROOT)]
    token_lengths = {}

    for name, run in runs.items():
        if run["method"] == "embedding" and run["model"]["key"] not in token_lengths:
            spec = CANDIDATES[run["model"]["key"]]
            token_lengths[spec.key] = token_length_stats(
                spec, texts, min(run["max_seq_length"], 10**9)
            )

    report = {
        "task": "4.1",
        "chunk_manifest_sha256": sha256_file(ROOT / MANIFEST_PATH),
        "query_set_path": QUERY_SET_PATH,
        "query_set_sha256": sha256_file(ROOT / QUERY_SET_PATH),
        "queries": len(query_set["queries"]),
        "summary": rows,
        "best_by_mrr@10": best,
        "paired_bootstrap_mrr@10": comparisons,
        "token_lengths": token_lengths,
        "bm25": bm25,
        "runs": [str(path.relative_to(ROOT)) for path in run_files],
    }
    report_path = OUTPUT_DIRECTORY / "embedding_benchmark_report.json"
    write_json(report_path, report)

    for row in rows:
        speed = (
            f", {row['chunks_per_second']} chunks/s, "
            f"query {row['single_query_median_ms']} ms, "
            f"peak RSS {row['peak_rss_mb']} MB"
            if "chunks_per_second" in row
            else ""
        )
        print(
            f"{row['name']}: MRR@10 {row['mrr@10']}, hit@1 {row['hit@1']}, "
            f"hit@5 {row['hit@5']}, nDCG@10 {row['ndcg@10']}{speed}"
        )

    for key, stats in token_lengths.items():
        print(
            f"{key}: max {stats['max_tokens']} tokens, "
            f"{stats['truncated_chunks']} chunks over {stats['max_seq_length']}"
        )

    for pair, result in comparisons.items():
        print(
            f"{pair}: MRR@10 {result['mean_difference']:+} "
            f"(95% CI {result['ci95_low']} to {result['ci95_high']})"
        )

    print(f"Saved report to {report_path}")


if __name__ == "__main__":
    main()
