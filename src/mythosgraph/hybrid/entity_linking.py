"""Exact curated alias mentions in questions, with original-text offsets."""

import re
from dataclasses import asdict, dataclass
from typing import Literal

from mythosgraph.extraction.entity_resolution import EntityRegistry, normalize_name

LINKER_VERSION = "1.0"
TOKEN = re.compile(r"\w[\w\u0300-\u036f]*", re.UNICODE)


@dataclass(frozen=True)
class LinkedMention:
    text: str
    start: int
    end: int
    status: str
    entity_id: str | None
    candidate_ids: tuple[str, ...]
    reason: str


@dataclass(frozen=True)
class QuestionEntities:
    linker_version: str
    status: Literal["linked", "needs_clarification", "no_match"]
    mentions: tuple[LinkedMention, ...]
    entity_ids: tuple[str, ...]
    coverage: str = "curated_mentions_only"

    def to_record(self):
        return asdict(self)


def link_question(question: str, registry: EntityRegistry) -> QuestionEntities:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string")
    if len(question) > 4000:
        raise ValueError("Question exceeds 4000 characters")
    names = set(registry.mention_names())
    max_tokens = max((len(TOKEN.findall(name)) for name in names), default=0)
    tokens = list(TOKEN.finditer(question))
    matches = []
    for index, token in enumerate(tokens):
        for end_token in tokens[index : index + max_tokens]:
            start, end = token.start(), end_token.end()
            text = question[start:end]
            if normalize_name(text) in names:
                matches.append((start, end, text))
    # Longest matching name wins an overlap; equal-length ties follow text order.
    selected = []
    for start, end, text in sorted(matches, key=lambda m: (-(m[1] - m[0]), m[0])):
        if any(start < previous[1] and end > previous[0] for previous in selected):
            continue
        selected.append((start, end, text))
    mentions = []
    for start, end, text in sorted(selected):
        resolution = registry.resolve(text)
        mentions.append(
            LinkedMention(
                text,
                start,
                end,
                resolution.status,
                resolution.entity_id,
                resolution.candidate_ids,
                resolution.reason,
            )
        )
    entity_ids = tuple(
        dict.fromkeys(m.entity_id for m in mentions if m.entity_id is not None)
    )
    status = (
        "needs_clarification"
        if any(m.status != "resolved" for m in mentions)
        else "linked"
        if mentions
        else "no_match"
    )
    return QuestionEntities(LINKER_VERSION, status, tuple(mentions), entity_ids)
