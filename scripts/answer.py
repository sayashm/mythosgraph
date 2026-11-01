"""Task 4.6: answer a question with an OpenAI model from retrieved chunks only.

Searches body chunks in Qdrant, drops parallel copies, and asks the model to
answer only from those passages with [C#] citations. Each answer is appended
to data/answers/answer_log.jsonl with tokens, time and (if prices are given)
cost. OPENAI_API_KEY comes from the environment or the project's .env.

    docker compose up -d qdrant
    HF_HUB_OFFLINE=1 uv run python scripts/answer.py "Why was Prometheus punished?" \\
        --model <openai-model>
    HF_HUB_OFFLINE=1 uv run python scripts/answer.py "..." --dry-run   # no API call
"""

import argparse
import json
import textwrap
from pathlib import Path

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    load_sentence_transformer,
    query_encoder,
)
from mythosgraph.generation.answer import (
    DEFAULT_CONTEXT_CHUNKS,
    INSTRUCTIONS,
    OpenAIClient,
    answer_question,
    append_answer_log,
    build_prompt,
    select_context,
)
from mythosgraph.generation.citations import add_citations, load_passages, load_sources
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    open_client,
)
from mythosgraph.retrieval.search import semantic_search

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = 20


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("question")
    parser.add_argument("--model", help="OpenAI model ID (required unless --dry-run)")
    parser.add_argument("--context", type=int, default=DEFAULT_CONTEXT_CHUNKS)
    parser.add_argument(
        "--prices",
        type=float,
        nargs=2,
        metavar=("INPUT", "OUTPUT"),
        help="USD per million input and output tokens, to log the cost",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL)
    args = parser.parse_args()

    if not args.dry_run and not args.model:
        parser.error("--model is required unless --dry-run")

    chunks, _, manifest = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    model = load_sentence_transformer(DEFAULT_CONFIG, args.device)
    vector = query_encoder(model, DEFAULT_CONFIG)([args.question])[0]
    client = open_client(ROOT, args.url)

    try:
        # Task 4.5: body chunks retrieve better than notes for these questions.
        results = semantic_search(
            client,
            collection_spec(DEFAULT_CONFIG, manifest["dimension"]),
            {chunk["chunk_id"]: chunk for chunk in chunks},
            vector,
            top_k=CANDIDATES,
            content_kinds=["body"],
        )
    finally:
        client.close()

    if args.dry_run:
        context = select_context(results, args.context)
        print(INSTRUCTIONS)
        print(build_prompt(args.question, context))
        return

    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")  # loads the key into this process only
    record = answer_question(
        args.question,
        results,
        OpenAIClient(args.model),
        args.context,
        tuple(args.prices) if args.prices else None,
    )
    chunks_by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    used_sources = {
        chunks_by_id[used["chunk_id"]]["source_id"] for used in record["used_chunks"]
    }
    add_citations(
        record, chunks_by_id, load_passages(ROOT, used_sources), load_sources(ROOT)
    )
    log_path = append_answer_log(ROOT, record)

    print(textwrap.fill(record["answer"], 100))
    print()
    for citation in record["citations"]:
        print(f"[{citation['label']}] {citation['display']}")
        print(f"     chunk {citation['chunk_id']} ({citation['content_kind']})")
    cited = {citation["label"] for citation in record["citations"]}
    unused = [
        entry["label"] for entry in record["context"] if entry["label"] not in cited
    ]
    if unused:
        print(f"Offered but not cited: {', '.join(unused)}")
    print()
    print(
        json.dumps(
            {
                key: record[key]
                for key in ("model", "valid", "validation_errors", "usage", "seconds")
            }
            | {"cost_usd": record["cost_usd"]}
        )
    )
    print(f"Logged to {log_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
