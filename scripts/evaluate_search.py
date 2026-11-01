"""Task 4.5: run the 45 labelled queries through Qdrant.

Scores two settings over the labelled TEI sources (all chunks, body chunks
only), checks that Qdrant ranks exactly like a numpy dot product over the
stored vectors, and times query encoding and search:

    docker compose up -d qdrant
    HF_HUB_OFFLINE=1 uv run python scripts/evaluate_search.py
"""

import argparse
import time
from pathlib import Path
from statistics import median

from mythosgraph.embeddings.benchmark import rank_by_scores
from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    load_sentence_transformer,
    query_encoder,
)
from mythosgraph.evaluation.retrieval_eval import (
    QUERY_SET_PATH,
    check_labels_exist,
    evaluate_rankings,
    load_query_set,
    paired_bootstrap,
)
from mythosgraph.ingestion.validation import sha256_file
from mythosgraph.processing.chunk_pipeline import write_json
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    open_client,
)
from mythosgraph.retrieval.search import semantic_search

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "data/benchmarks/vector_search/search_eval_report.json"
SETTINGS = {"tei_all": None, "tei_body": ["body"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--url", default=DEFAULT_QDRANT_URL)
    args = parser.parse_args()

    chunks, vectors, manifest = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    query_set = load_query_set(ROOT / QUERY_SET_PATH)
    label_sources = query_set["label_sources"]
    chunks_by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])

    model = load_sentence_transformer(DEFAULT_CONFIG, args.device)
    encode = query_encoder(model, DEFAULT_CONFIG)
    questions = [query["query"] for query in query_set["queries"]]
    encode(questions[:4])  # warm-up
    encode_ms = []

    for question in questions:
        started = time.perf_counter()
        encode([question])
        encode_ms.append((time.perf_counter() - started) * 1000)

    query_vectors = encode(questions)
    client = open_client(ROOT, args.url)
    report = {
        "task": "4.5",
        "collection": spec.name,
        "server": args.url,
        "query_set_sha256": sha256_file(ROOT / QUERY_SET_PATH),
        "embedding_vectors_sha256": manifest["vectors_sha256"],
        "queries": len(questions),
        "query_encode_median_ms": round(median(encode_ms), 1),
        "settings": {},
    }

    try:
        for name, content_kinds in SETTINGS.items():
            rows = [
                row
                for row, chunk in enumerate(chunks)
                if chunk["source_id"] in label_sources
                and (content_kinds is None or chunk["content_kind"] in content_kinds)
            ]
            scored = [chunks[row] for row in rows]
            check_labels_exist(query_set, scored)
            search_ms = []
            rankings = {}
            numpy_rankings = {}

            for query, vector in zip(query_set["queries"], query_vectors, strict=True):
                search = dict(source_ids=label_sources, content_kinds=content_kinds)
                started = time.perf_counter()
                semantic_search(client, spec, chunks_by_id, vector, 10, **search)
                search_ms.append((time.perf_counter() - started) * 1000)
                # The whole ranking is needed for nDCG's ideal ordering.
                results = semantic_search(
                    client, spec, chunks_by_id, vector, len(scored), **search
                )
                rankings[query["query_id"]] = [
                    chunks_by_id[result["chunk_id"]] for result in results
                ]
                numpy_rankings[query["query_id"]] = rank_by_scores(
                    vectors[rows] @ vector, scored
                )

            top10_equal = sum(
                [chunk["chunk_id"] for chunk in rankings[key][:10]]
                == [chunk["chunk_id"] for chunk in numpy_rankings[key][:10]]
                for key in rankings
            )
            report["settings"][name] = {
                "source_ids": label_sources,
                "content_kinds": content_kinds,
                "scored_chunks": len(scored),
                "search_top10_median_ms": round(median(search_ms), 1),
                "top10_equal_to_numpy": top10_equal,
                "retrieval": evaluate_rankings(query_set, rankings),
                "numpy_retrieval": evaluate_rankings(query_set, numpy_rankings),
            }
    finally:
        client.close()

    settings = report["settings"]
    report["paired_bootstrap_mrr@10"] = {
        "tei_body - tei_all": paired_bootstrap(
            settings["tei_body"]["retrieval"]["strict"]["per_query"],
            settings["tei_all"]["retrieval"]["strict"]["per_query"],
        )
    }
    write_json(REPORT_PATH, report)

    print(f"Query encoding: median {report['query_encode_median_ms']} ms")
    for name, setting in settings.items():
        strict = setting["retrieval"]["strict"]["aggregate"]
        numpy_strict = setting["numpy_retrieval"]["strict"]["aggregate"]
        print(
            f"{name}: {setting['scored_chunks']} chunks, MRR@10 {strict['mrr@10']} "
            f"(numpy {numpy_strict['mrr@10']}), hit@1 {strict['hit@1']}, "
            f"hit@5 {strict['hit@5']}, hit@10 {strict['hit@10']}, "
            f"nDCG@10 {strict['ndcg@10']}; top 10 equal to numpy "
            f"{setting['top10_equal_to_numpy']}/{len(questions)}; "
            f"search {setting['search_top10_median_ms']} ms"
        )
    for pair, result in report["paired_bootstrap_mrr@10"].items():
        print(
            f"{pair}: MRR@10 {result['mean_difference']:+} "
            f"(95% CI {result['ci95_low']} to {result['ci95_high']})"
        )
    print(f"Saved {REPORT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
