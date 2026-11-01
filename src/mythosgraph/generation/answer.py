from __future__ import annotations

import json
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

PROMPT_VERSION = "answer-v3"
ANSWER_LOG_PATH = "data/answers/answer_log.jsonl"
DEFAULT_CONTEXT_CHUNKS = 6
# Two chunks are the same evidence if most of the shorter one's word
# 5-grams also occur in the other (parallel versions of one translation).
SHINGLE_SIZE = 5
DUPLICATE_CONTAINMENT = 0.5
CITATION_PATTERN = re.compile(r"\[(C\d+)\]")

INSTRUCTIONS = """\
You answer questions about Greek mythology using only the numbered source \
passages in the user message.

Rules:
- Use only facts stated in the passages. Do not add outside knowledge, even \
if you know the answer.
- After each sentence that states a fact, cite the passages that support it, \
for example [C2] or [C1][C3].
- If the passages do not answer the question, set insufficient_evidence to \
true and say briefly that the provided sources do not answer it. Do not cite \
passages for that statement; cite only passages for facts they actually state \
(for example the part of the question they do answer).
- If the passages disagree, give each version with its citation.
- used_passages must list exactly the passages cited in the answer text, for \
example ["C1", "C3"], and be empty if the answer cites none.
"""

ANSWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "insufficient_evidence": {"type": "boolean"},
        "used_passages": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "insufficient_evidence", "used_passages"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    output_tokens: int


class LLMClient(Protocol):
    def generate(
        self, instructions: str, prompt: str, schema: dict[str, Any]
    ) -> LLMResponse: ...


class OpenAIClient:
    """OpenAI Responses API with a strict JSON schema; nothing is stored."""

    def __init__(self, model: str, client: Any = None):
        if client is None:
            from openai import OpenAI

            client = OpenAI()  # reads OPENAI_API_KEY from the environment
        self.model = model
        self.client = client

    def generate(
        self, instructions: str, prompt: str, schema: dict[str, Any]
    ) -> LLMResponse:
        response = self.client.responses.create(
            model=self.model,
            instructions=instructions,
            input=prompt,
            text={
                "format": {
                    "type": "json_schema",
                    "name": "grounded_answer",
                    "schema": schema,
                    "strict": True,
                }
            },
            store=False,
        )
        return LLMResponse(
            text=response.output_text,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )


def _shingles(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"\w+", text.lower())
    return {
        tuple(words[index : index + SHINGLE_SIZE])
        for index in range(max(1, len(words) - SHINGLE_SIZE + 1))
    }


def select_context(
    results: Sequence[dict[str, Any]], limit: int = DEFAULT_CONTEXT_CHUNKS
) -> list[dict[str, Any]]:
    """Best-ranked results, skipping parallel copies of chunks already chosen.

    The corpus holds several editions of the same translation (for example
    the Library as TEI and as PDF); a copy adds no evidence, only tokens.
    """
    selected: list[dict[str, Any]] = []
    selected_shingles: list[set[tuple[str, ...]]] = []

    for result in results:
        shingles = _shingles(result["text"])
        duplicate = any(
            len(shingles & other) / min(len(shingles), len(other))
            > DUPLICATE_CONTAINMENT
            for other in selected_shingles
        )

        if not duplicate:
            selected.append(result)
            selected_shingles.append(shingles)

        if len(selected) == limit:
            break

    return selected


def build_prompt(question: str, context: Sequence[dict[str, Any]]) -> str:
    blocks = [
        f"[C{index}] {result['source_id']} | {', '.join(result['references'])}\n"
        f"{result['text']}"
        for index, result in enumerate(context, 1)
    ]
    return "Source passages:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {question}"


def check_answer(
    payload: dict[str, Any], context: Sequence[dict[str, Any]]
) -> list[str]:
    """Problems with the model's answer; an empty list means it passed."""
    labels = {f"C{index}" for index in range(1, len(context) + 1)}
    cited = set(CITATION_PATTERN.findall(payload["answer"]))
    used = set(payload["used_passages"])
    errors = []

    if unknown := sorted((cited | used) - labels):
        errors.append(f"unknown passages {unknown}")
    if cited != used:
        errors.append(
            f"cited {sorted(cited)} but listed {sorted(used)} in used_passages"
        )
    if not payload["insufficient_evidence"] and not cited:
        errors.append("answer cites no passage")

    return errors


def answer_question(
    question: str,
    search_results: Sequence[dict[str, Any]],
    llm: LLMClient,
    context_limit: int = DEFAULT_CONTEXT_CHUNKS,
    prices_per_million: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Answer from the retrieved chunks only and return a full log record."""
    context = select_context(search_results, context_limit)
    prompt = build_prompt(question, context)
    started = time.perf_counter()
    response = llm.generate(INSTRUCTIONS, prompt, ANSWER_SCHEMA)
    seconds = time.perf_counter() - started

    try:
        payload = json.loads(response.text)
        errors = check_answer(payload, context)
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        payload = {
            "answer": response.text,
            "insufficient_evidence": None,
            "used_passages": [],
        }
        errors = [f"answer is not valid JSON for the schema: {error}"]

    labels = {f"C{index}": result for index, result in enumerate(context, 1)}
    cost = None

    if prices_per_million:
        input_price, output_price = prices_per_million
        cost = round(
            (
                response.input_tokens * input_price
                + response.output_tokens * output_price
            )
            / 1_000_000,
            6,
        )

    return {
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "question": question,
        "prompt_version": PROMPT_VERSION,
        "model": response.model,
        "answer": payload["answer"],
        "insufficient_evidence": payload["insufficient_evidence"],
        "valid": not errors,
        "validation_errors": errors,
        "used_chunks": [
            {"label": label, "chunk_id": labels[label]["chunk_id"]}
            for label in payload["used_passages"]
            if label in labels
        ],
        "context": [
            {
                "label": label,
                "chunk_id": result["chunk_id"],
                "source_id": result["source_id"],
                "references": result["references"],
                "score": result["score"],
                "text_sha256": result.get("text_sha256"),
            }
            for label, result in labels.items()
        ],
        "retrieved_candidates": len(search_results),
        "usage": {
            "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens,
        },
        "seconds": round(seconds, 2),
        "cost_usd": cost,
    }


def append_answer_log(project_root: Path, record: dict[str, Any]) -> Path:
    file_path = project_root / ANSWER_LOG_PATH
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with file_path.open("a", encoding="utf-8") as log:
        log.write(json.dumps(record, ensure_ascii=False) + "\n")

    return file_path
