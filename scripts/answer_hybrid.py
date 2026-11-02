"""Answer a question through the complete evidence-backed hybrid pipeline."""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path

from dotenv import load_dotenv
from neo4j.exceptions import DriverError, Neo4jError

from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.hybrid.answer_generation import HybridOpenAIClient
from mythosgraph.hybrid.pipeline import answer_hybrid
from mythosgraph.hybrid.vector_retrieval import VectorRetriever

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--corpus-root", type=Path, required=True)
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    parser.add_argument("--model", required=True)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default="http://localhost:6333")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--max-chars", type=int, default=12000)
    parser.add_argument("--context-window", type=int, default=32768)
    parser.add_argument("--max-output-tokens", type=int, default=2048)
    args = parser.parse_args()
    load_dotenv(args.corpus_root / ".env")
    load_dotenv(args.env_file, override=True)
    registry = load_entity_registry(ROOT / "data/entity_registry.json")

    class LazyModel:
        def generate(self, *params):
            client = HybridOpenAIClient(
                args.model,
                context_window=args.context_window,
                max_output_tokens=args.max_output_tokens,
            )
            return client.generate(*params)

    with ExitStack() as stack:
        database = "neo4j"
        driver = None
        try:
            config = Neo4jConfig.from_environment()
            database = config.database
            driver = stack.enter_context(connect(config))
        except (ValueError, DriverError, Neo4jError):
            pass
        retriever = VectorRetriever.from_project(
            args.corpus_root, url=args.url, device=args.device
        )
        stack.callback(retriever.close)
        result = answer_hybrid(
            args.question,
            registry,
            retriever,
            LazyModel(),
            driver,
            database=database,
            depth=args.depth,
            top_k=args.top_k,
            max_chars=args.max_chars,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
