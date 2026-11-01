from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class EmbeddingModelSpec:
    """A pinned Sentence Transformers model and how it encodes queries/documents.

    ``query_prompt`` is a literal prefix; ``query_prompt_name`` and
    ``document_prompt_name`` name prompts stored in the model's own config.
    """

    key: str
    model_id: str
    revision: str
    query_prompt: str | None = None
    query_prompt_name: str | None = None
    document_prompt_name: str | None = None
    extra_dependency_group: str | None = None

    def to_record(self) -> dict[str, str | None]:
        return asdict(self)


# Revisions are the Hugging Face commits already in the local cache.
CANDIDATES = {
    spec.key: spec
    for spec in (
        EmbeddingModelSpec(
            key="bge-small-en-v1.5",
            model_id="BAAI/bge-small-en-v1.5",
            revision="5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
            query_prompt="Represent this sentence for searching relevant passages: ",
        ),
        EmbeddingModelSpec(
            key="embeddinggemma-2",
            model_id="google/embeddinggemma-2",
            revision="f9972ac22e696a105c482202646979e33e4b5a1e",
            query_prompt_name="query",
            document_prompt_name="document",
            extra_dependency_group="benchmark",
        ),
        EmbeddingModelSpec(
            key="qwen3-embedding-0.6b",
            model_id="Qwen/Qwen3-embedding-0.6B",
            revision="97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3",
            query_prompt_name="query",
        ),
    )
}
