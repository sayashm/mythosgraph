"""Run paired Vector, Graph, Hybrid baselines on the frozen Phase 8 questions."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path

from dotenv import load_dotenv

from mythosgraph.evaluation.phase8_baselines import METHODS, run_question
from mythosgraph.evaluation.phase8_ground_truth import (
    GROUND_TRUTH_PATH,
    audit_ground_truth,
)
from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH, load_question_set
from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.hybrid.answer_generation import PROMPT_VERSION, HybridOpenAIClient
from mythosgraph.hybrid.context_fusion import FUSION_VERSION
from mythosgraph.hybrid.graph_retrieval import PLANNER_VERSION
from mythosgraph.hybrid.vector_retrieval import VectorRetriever
from mythosgraph.retrieval.qdrant_store import DEFAULT_QDRANT_URL

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "data/answers/phase8"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temp.replace(path)


def graph_snapshot(driver, database: str) -> dict:
    with driver.session(database=database) as session:
        counts = {
            row["label"]: row["count"]
            for row in session.run(
                "UNWIND ['Source', 'Passage', 'Entity', 'Claim'] AS label "
                "CALL (label) { MATCH (n) WHERE label IN labels(n) RETURN count(n) AS count } "
                "RETURN label, count"
            )
        }
        reviewed_links = session.run(
            "MATCH ()-[r]->() WHERE type(r) IN "
            "['ALTERNATIVE_ACCOUNT', 'CONTRADICTS'] RETURN count(r) AS n"
        ).single()["n"]
    return {"node_counts": counts, "reviewed_account_links": reviewed_links}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gpt-5.4-mini")
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL)
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--graph-limit", type=int, default=25)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--max-chars", type=int, default=12000)
    parser.add_argument("--max-items", type=int, default=12)
    parser.add_argument("--context-window", type=int, default=32768)
    parser.add_argument("--max-output-tokens", type=int, default=2048)
    args = parser.parse_args()
    audit_ground_truth(ROOT)
    question_set, _ = load_question_set(ROOT)
    load_dotenv(args.env_file, override=True)
    config = Neo4jConfig.from_environment()
    registry_path = ROOT / "data/entity_registry.json"
    registry = load_entity_registry(registry_path)
    settings = {
        "model_requested": args.model,
        "prompt_version": PROMPT_VERSION,
        "fusion_version": FUSION_VERSION,
        "planner_version": PLANNER_VERSION,
        "device": args.device,
        "qdrant_url": args.url,
        "database": config.database,
        "depth": args.depth,
        "graph_limit": args.graph_limit,
        "top_k": args.top_k,
        "max_chars": args.max_chars,
        "max_items": args.max_items,
        "context_window": args.context_window,
        "max_output_tokens": args.max_output_tokens,
    }
    with ExitStack() as stack:
        driver = stack.enter_context(connect(config))
        retriever = VectorRetriever.from_project(ROOT, url=args.url, device=args.device)
        stack.callback(retriever.close)
        snapshot = graph_snapshot(driver, config.database)
        if snapshot["node_counts"]["Claim"] == 0:
            print(
                "Graph coverage: 0 approved claims. Graph-only answers will abstain.",
                flush=True,
            )
        manifest = {
            "run_schema_version": "1.0",
            "question_set_sha256": digest(ROOT / QUESTION_SET_PATH),
            "ground_truth_sha256": digest(ROOT / GROUND_TRUTH_PATH),
            "source_manifest_sha256": digest(ROOT / "data/sources.json"),
            "entity_registry_sha256": digest(registry_path),
            "index_manifest_sha256": digest(
                ROOT / "data/index/qdrant_server_index_manifest.json"
            )
            if args.url == DEFAULT_QDRANT_URL
            else None,
            "vector_provenance": retriever.provenance,
            "graph_snapshot": snapshot,
            "settings": settings,
            "methods": list(METHODS),
            "method_description": "Same generator and context budget; Vector and Graph ablate the other retrieval channel. Hybrid keeps production vector-skip routing.",
        }
        run_dir = args.run_dir or RUNS / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        manifest_path = run_dir / "manifest.json"
        if manifest_path.exists():
            if json.loads(manifest_path.read_text(encoding="utf-8")) != manifest:
                raise ValueError(
                    "Run settings or data snapshot changed; start a new run"
                )
        else:
            write_json(manifest_path, manifest)
        llm = HybridOpenAIClient(
            args.model,
            context_window=args.context_window,
            max_output_tokens=args.max_output_tokens,
        )
        counts = Counter()
        for item in question_set["questions"]:
            path = run_dir / f"{item['question_id']}.json"
            if path.exists():
                previous = json.loads(path.read_text(encoding="utf-8"))
                if previous["question"] != item["question"] or set(
                    previous["results"]
                ) != set(METHODS):
                    raise ValueError(f"Invalid saved question record: {path}")
                counts.update(
                    {
                        method: int(
                            previous["results"][method]["response"]["Answer"]["status"]
                            == "answered"
                        )
                        for method in METHODS
                    }
                )
                print(f"{item['question_id']} resumed", flush=True)
                continue
            results = run_question(
                item["question"],
                registry,
                retriever,
                driver,
                llm,
                database=config.database,
                depth=args.depth,
                graph_limit=args.graph_limit,
                top_k=args.top_k,
                max_chars=args.max_chars,
                max_items=args.max_items,
            )
            write_json(
                path,
                {
                    "question_id": item["question_id"],
                    "category": item["category"],
                    "question": item["question"],
                    "results": results,
                },
            )
            counts.update(
                {
                    method: int(
                        results[method]["response"]["Answer"]["status"] == "answered"
                    )
                    for method in METHODS
                }
            )
            print(
                f"{item['question_id']} "
                + " ".join(
                    f"{method}={results[method]['response']['Answer']['status']}"
                    for method in METHODS
                ),
                flush=True,
            )
    print(
        f"Saved {run_dir} ({len(question_set['questions'])} paired questions). Answered: {dict(counts)}"
    )


if __name__ == "__main__":
    main()
