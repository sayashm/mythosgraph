"""Audited Qdrant evidence retrieval for hybrid plans."""

from pathlib import Path

import numpy as np
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from mythosgraph.demo_runtime import MANIFEST as DEMO_MANIFEST
from mythosgraph.demo_runtime import load_demo_corpus
from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    load_sentence_transformer,
    query_encoder,
)
from mythosgraph.generation.citations import build_citation, load_passages, load_sources
from mythosgraph.hybrid.routing import classify_question
from mythosgraph.retrieval.qdrant_index import check_index_manifest
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    check_collection,
    client_mode,
    collection_spec,
    open_client,
)
from mythosgraph.retrieval.search import semantic_search


class VectorRetriever:
    def __init__(
        self, client, spec, chunks_by_id, encode, passages, sources, provenance=None
    ):
        self.client, self.spec, self.chunks_by_id = client, spec, chunks_by_id
        self.encode, self.passages, self.sources = encode, passages, sources
        self.provenance = provenance or {}

    @classmethod
    def from_project(cls, root: Path, *, url=DEFAULT_QDRANT_URL, device="mps"):
        demo = (root / DEMO_MANIFEST).is_file()
        if demo:
            chunks, _, manifest, passages, sources = load_demo_corpus(root)
        else:
            chunks, _, manifest = load_corpus_embeddings(root, DEFAULT_CONFIG)
        spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])
        client = open_client(root, url)
        try:
            check_collection(client, spec)
            check_index_manifest(root, spec, manifest, client_mode(client))
            if not demo:
                sources = load_sources(root)
                passages = load_passages(root, {c["source_id"] for c in chunks})
            encoder = None

            def encode(texts):
                nonlocal encoder
                if encoder is None:
                    encoder = query_encoder(
                        load_sentence_transformer(DEFAULT_CONFIG, device),
                        DEFAULT_CONFIG,
                    )
                return encoder(texts)

            return cls(
                client,
                spec,
                {c["chunk_id"]: c for c in chunks},
                encode,
                passages,
                sources,
                {
                    "collection": spec.name,
                    "embedding_cache_key": manifest["cache_key"],
                    "vectors_sha256": manifest["vectors_sha256"],
                    "chunk_manifest_sha256": manifest["chunk_manifest_sha256"],
                },
            )
        except Exception:
            client.close()
            raise

    def retrieve(self, question, *, top_k=20, source_ids=None):
        classify_question(question)
        if type(top_k) is not int or not 1 <= top_k <= 100:
            raise ValueError("top_k must be 1–100")
        if source_ids is not None and (
            not isinstance(source_ids, (list, tuple))
            or not source_ids
            or any(s not in self.sources for s in source_ids)
        ):
            raise ValueError("Source filter must contain known source IDs")
        vectors = np.asarray(self.encode([question]), dtype=np.float32)
        if (
            vectors.shape != (1, self.spec.dimension)
            or not np.isfinite(vectors).all()
            or np.linalg.norm(vectors[0]) == 0
        ):
            raise ValueError("Query encoder returned an invalid vector")
        try:
            hits = semantic_search(
                self.client,
                self.spec,
                self.chunks_by_id,
                vectors[0],
                top_k=top_k,
                source_ids=source_ids,
                content_kinds=["body"],
            )
        except (ResponseHandlingException, UnexpectedResponse):
            return {
                "status": "vector_unavailable",
                "results": [],
                "error": "qdrant_read_failed",
                "provenance": self.provenance,
            }
        except ValueError:
            return {
                "status": "invalid_evidence",
                "results": [],
                "error": "index_corpus_mismatch",
                "provenance": self.provenance,
            }
        results = []
        for hit in hits:
            citation, errors = build_citation(
                "V" + str(hit["rank"]),
                self.chunks_by_id[hit["chunk_id"]],
                self.passages,
                self.sources,
                hit["text_sha256"],
            )
            if errors:
                return {
                    "status": "invalid_evidence",
                    "results": [],
                    "error": "citation_verification_failed",
                    "provenance": self.provenance,
                }
            results.append({**hit, "citation": citation})
        return {
            "status": "evidence" if results else "empty",
            "results": results,
            "top_k": top_k,
            "content_kinds": ["body"],
            "source_ids": source_ids,
            "provenance": self.provenance,
        }

    def close(self):
        self.client.close()


def retrieve_vector(
    question, retriever, graph_result=None, *, top_k=20, source_ids=None
):
    route = classify_question(question)
    graph_sufficient = (
        graph_result is not None
        and graph_result.get("question") == question
        and graph_result.get("vector_required") is False
        and graph_result.get("status") == "evidence"
        and bool(graph_result.get("evidence"))
        and not graph_result.get("truncated", False)
    )
    if route.category == "relational" and graph_sufficient:
        return {
            "question": question,
            "status": "skipped",
            "reason": "complete_graph_evidence",
            "results": [],
            "route": route.to_record(),
        }
    result = retriever.retrieve(question, top_k=top_k, source_ids=source_ids)
    return {
        "question": question,
        **result,
        "route": route.to_record(),
        "reason": "route_or_graph_fallback",
    }
