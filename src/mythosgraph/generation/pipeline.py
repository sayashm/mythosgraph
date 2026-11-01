from __future__ import annotations

from pathlib import Path
from typing import Any

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    load_corpus_embeddings,
    load_sentence_transformer,
    query_encoder,
)
from mythosgraph.generation.answer import (
    DEFAULT_CONTEXT_CHUNKS,
    LLMClient,
    answer_question,
)
from mythosgraph.generation.citations import add_citations, load_passages, load_sources
from mythosgraph.retrieval.qdrant_store import (
    DEFAULT_QDRANT_URL,
    collection_spec,
    open_client,
)
from mythosgraph.retrieval.search import semantic_search

# Task 4.5: body chunks retrieve better than notes for these questions.
SEARCH_CONTENT_KINDS = ("body",)
SEARCH_CANDIDATES = 20


class GroundedAnswerer:
    """Retrieve from Qdrant, answer with an LLM, attach checked citations.

    Loads the audited chunks, the query encoder and all passages once, so
    many questions can be answered in one process.
    """

    def __init__(
        self, project_root: Path, url: str = DEFAULT_QDRANT_URL, device: str = "mps"
    ):
        self.chunks, _, manifest = load_corpus_embeddings(project_root, DEFAULT_CONFIG)
        self.chunks_by_id = {chunk["chunk_id"]: chunk for chunk in self.chunks}
        self.spec = collection_spec(DEFAULT_CONFIG, manifest["dimension"])
        self.encode = query_encoder(
            load_sentence_transformer(DEFAULT_CONFIG, device), DEFAULT_CONFIG
        )
        self.client = open_client(project_root, url)
        self.sources = load_sources(project_root)
        self.passages = load_passages(
            project_root, {chunk["source_id"] for chunk in self.chunks}
        )

    def retrieve(self, question: str) -> list[dict[str, Any]]:
        return semantic_search(
            self.client,
            self.spec,
            self.chunks_by_id,
            self.encode([question])[0],
            top_k=SEARCH_CANDIDATES,
            content_kinds=list(SEARCH_CONTENT_KINDS),
        )

    def answer(
        self,
        question: str,
        llm: LLMClient,
        context_limit: int = DEFAULT_CONTEXT_CHUNKS,
        prices_per_million: tuple[float, float] | None = None,
    ) -> dict[str, Any]:
        record = answer_question(
            question,
            self.retrieve(question),
            llm,
            context_limit,
            prices_per_million,
        )
        return add_citations(record, self.chunks_by_id, self.passages, self.sources)

    def close(self) -> None:
        self.client.close()
