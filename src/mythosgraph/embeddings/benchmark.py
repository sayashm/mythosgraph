from __future__ import annotations

import platform
import resource
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np

from mythosgraph.embeddings.models import EmbeddingModelSpec
from mythosgraph.evaluation.retrieval_eval import (
    QUERY_SET_PATH,
    check_labels_exist,
    evaluate_rankings,
    load_query_set,
)
from mythosgraph.processing.chunk_pipeline import (
    audit_chunk_corpus,
    load_corpus_chunks,
)
from mythosgraph.processing.chunking import ChunkRecord
from mythosgraph.retrieval.bm25 import BM25

WARMUP_TEXTS = 8


def load_benchmark_inputs(
    project_root: Path,
) -> tuple[list[ChunkRecord], dict[str, Any], list[int]]:
    """Audited corpus, query set, and indices of chunks from labelled sources.

    All chunks are embedded (throughput), but retrieval is scored only over the
    sources the labels come from, so parallel versions do not count as misses.
    """
    audit_chunk_corpus(project_root)
    chunks = load_corpus_chunks(project_root)
    query_set = load_query_set(project_root / QUERY_SET_PATH)
    label_sources = set(query_set["label_sources"])
    indices = [
        index
        for index, chunk in enumerate(chunks)
        if chunk["source_id"] in label_sources
    ]
    check_labels_exist(query_set, [chunks[index] for index in indices])
    return chunks, query_set, indices


def rank_by_scores(
    scores: Sequence[float], chunks: Sequence[ChunkRecord]
) -> list[ChunkRecord]:
    """Highest score first; ties keep corpus order so rankings are stable."""
    order = np.argsort(-np.asarray(scores, dtype=np.float64), kind="stable")
    return [chunks[int(index)] for index in order]


def score_retrieval(
    query_set: Mapping[str, Any],
    chunks: Sequence[ChunkRecord],
    score_query: Callable[[int], Sequence[float]],
) -> dict[str, Any]:
    rankings = {
        query["query_id"]: rank_by_scores(score_query(position), chunks)
        for position, query in enumerate(query_set["queries"])
    }
    return evaluate_rankings(query_set, rankings)


def run_bm25_baseline(project_root: Path) -> dict[str, Any]:
    chunks, query_set, indices = load_benchmark_inputs(project_root)
    scored = [chunks[index] for index in indices]
    index = BM25([chunk["text"] for chunk in scored])
    queries = [query["query"] for query in query_set["queries"]]
    return {
        "method": "bm25",
        "config": {"k1": index.k1, "b": index.b, "tokenizer": r"lowercase \w+"},
        "scored_chunks": len(scored),
        "retrieval": score_retrieval(
            query_set, scored, lambda position: index.scores(queries[position])
        ),
    }


def token_length_stats(
    spec: EmbeddingModelSpec, texts: Sequence[str], max_seq_length: int
) -> dict[str, Any]:
    """Token counts of the raw chunk texts (special tokens included).

    Document prompts add a few tokens on top; the margin is reported.
    """
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        spec.model_id, revision=spec.revision, local_files_only=True
    )
    lengths = sorted(len(ids) for ids in tokenizer(list(texts))["input_ids"])
    return {
        "max_seq_length": max_seq_length,
        "max_tokens": lengths[-1],
        "median_tokens": lengths[len(lengths) // 2],
        "p99_tokens": lengths[int(0.99 * (len(lengths) - 1))],
        "truncated_chunks": sum(length > max_seq_length for length in lengths),
        "margin_tokens": max_seq_length - lengths[-1],
    }


def _peak_rss_mb() -> float:
    # ru_maxrss is bytes on macOS and kilobytes on Linux.
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    scale = 2**20 if platform.system() == "Darwin" else 2**10
    return round(peak / scale, 1)


def _mps_allocated_mb(device: str) -> float | None:
    import torch

    if device != "mps":
        return None
    return round(torch.mps.driver_allocated_memory() / 2**20, 1)


def run_model_benchmark(
    project_root: Path,
    spec: EmbeddingModelSpec,
    device: str,
    batch_size: int = 32,
) -> dict[str, Any]:
    """Load one pinned model, embed the whole corpus, and score retrieval."""
    import sentence_transformers
    import torch
    import transformers
    from sentence_transformers import SentenceTransformer

    chunks, query_set, indices = load_benchmark_inputs(project_root)
    documents = [chunk["text"] for chunk in chunks]
    queries = [query["query"] for query in query_set["queries"]]
    rss_before_load = _peak_rss_mb()

    started = time.perf_counter()
    model = SentenceTransformer(
        spec.model_id,
        device=device,
        revision=spec.revision,
        local_files_only=True,
    )
    load_seconds = time.perf_counter() - started
    rss_after_load = _peak_rss_mb()

    def encode_documents(texts: Sequence[str]) -> np.ndarray:
        return model.encode(
            list(texts),
            batch_size=batch_size,
            prompt_name=spec.document_prompt_name,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

    def encode_queries(texts: Sequence[str]) -> np.ndarray:
        return model.encode(
            list(texts),
            batch_size=batch_size,
            prompt=spec.query_prompt,
            prompt_name=spec.query_prompt_name,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )

    encode_documents(documents[:WARMUP_TEXTS])
    encode_queries(queries[:WARMUP_TEXTS])

    started = time.perf_counter()
    document_embeddings = encode_documents(documents)
    document_seconds = time.perf_counter() - started

    single_query_seconds = []
    for query in queries:
        started = time.perf_counter()
        encode_queries([query])
        single_query_seconds.append(time.perf_counter() - started)

    query_embeddings = encode_queries(queries)
    scored = [chunks[index] for index in indices]
    scores = query_embeddings @ document_embeddings[indices].T
    words = sum(chunk["word_count"] for chunk in chunks)
    first_parameter = next(model.parameters())

    return {
        "method": "embedding",
        "model": spec.to_record(),
        "device": device,
        "batch_size": batch_size,
        "dimension": int(document_embeddings.shape[1]),
        "parameters": sum(parameter.numel() for parameter in model.parameters()),
        "weights_dtype": str(first_parameter.dtype).removeprefix("torch."),
        "max_seq_length": model.max_seq_length,
        "embedded_chunks": len(documents),
        "embedded_words": words,
        "scored_chunks": len(scored),
        "timing": {
            "load_seconds": round(load_seconds, 2),
            "corpus_seconds": round(document_seconds, 2),
            "chunks_per_second": round(len(documents) / document_seconds, 1),
            "words_per_second": round(words / document_seconds, 1),
            "single_query_median_ms": round(median(single_query_seconds) * 1000, 1),
        },
        "memory": {
            "peak_rss_before_load_mb": rss_before_load,
            "peak_rss_after_load_mb": rss_after_load,
            "peak_rss_mb": _peak_rss_mb(),
            "mps_driver_allocated_mb": _mps_allocated_mb(device),
        },
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
            "torch": torch.__version__,
            "sentence_transformers": sentence_transformers.__version__,
            "transformers": transformers.__version__,
        },
        "retrieval": score_retrieval(
            query_set, scored, lambda position: scores[position]
        ),
    }
