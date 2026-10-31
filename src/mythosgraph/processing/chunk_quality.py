from __future__ import annotations

from collections import Counter
from typing import Any

from mythosgraph.ingestion.schema import PassageRecord
from mythosgraph.processing.chunking import (
    ChunkRecord,
    chunk_kinds,
    count_words,
    ends_sentence,
    group_by_passage_id,
    starts_sentence,
)

TINY_CHUNK_WORDS = 20


def _distribution(values: list[int]) -> dict[str, float | int]:
    ordered = sorted(values)

    def rank(quantile: float) -> int:
        return ordered[min(len(ordered) - 1, int(quantile * len(ordered)))]

    return {
        "min": ordered[0],
        "p10": rank(0.1),
        "median": rank(0.5),
        "p90": rank(0.9),
        "max": ordered[-1],
        "mean": round(sum(ordered) / len(ordered), 1),
    }


def _cut_counts(texts: list[str]) -> dict[str, int | float]:
    start_cuts = sum(not starts_sentence(text) for text in texts)
    end_cuts = sum(not ends_sentence(text) for text in texts)
    either = sum(not starts_sentence(text) or not ends_sentence(text) for text in texts)
    return {
        "start_cuts": start_cuts,
        "end_cuts": end_cuts,
        "units_with_cut": either,
        "cut_rate": round(either / len(texts), 3),
    }


def passage_baseline(passages: list[PassageRecord]) -> dict[str, Any]:
    """Sentence-cut counts of the passages themselves, before any chunking."""
    texts = [str(passage["text"]) for passage in passages]
    return {
        "passages": len(passages),
        "words": sum(count_words(text) for text in texts),
        **_cut_counts(texts),
    }


def chunk_quality(
    chunks: list[ChunkRecord], passages: list[PassageRecord]
) -> dict[str, Any]:
    """Measure length, redundancy, sentence cuts, and section mixing."""
    passage_by_id = {str(passage["passage_id"]): passage for passage in passages}
    group_by_id = group_by_passage_id(passages)
    word_counts = [int(chunk["word_count"]) for chunk in chunks]
    passage_words = sum(count_words(str(passage["text"])) for passage in passages)
    normalized = Counter(" ".join(str(chunk["text"]).split()) for chunk in chunks)
    chunks_per_passage = Counter(
        passage_id for chunk in chunks for passage_id in chunk["passage_ids"]
    )
    mixed_note_body = 0
    cross_group = 0

    for chunk in chunks:
        has_note, has_body, groups = chunk_kinds(chunk, passage_by_id, group_by_id)
        mixed_note_body += has_note and has_body
        cross_group += len(groups) > 1

    return {
        "chunks": len(chunks),
        "word_count": _distribution(word_counts),
        "tiny_chunks": sum(count < TINY_CHUNK_WORDS for count in word_counts),
        "passage_words": passage_words,
        "chunk_words": sum(word_counts),
        "redundancy": round(sum(word_counts) / passage_words, 3),
        "duplicate_chunks": sum(count - 1 for count in normalized.values()),
        **_cut_counts([str(chunk["text"]) for chunk in chunks]),
        "multi_passage_chunks": sum(len(chunk["passage_ids"]) > 1 for chunk in chunks),
        "multi_page_chunks": sum(len(chunk["pages"]) > 1 for chunk in chunks),
        "mixed_note_body_chunks": mixed_note_body,
        "cross_group_chunks": cross_group,
        "split_passages": sum(count > 1 for count in chunks_per_passage.values()),
    }


def _sample(label: str, chunk: ChunkRecord) -> dict[str, Any]:
    text = str(chunk["text"])
    return {
        "label": label,
        "chunk_id": chunk["chunk_id"],
        "word_count": chunk["word_count"],
        "passage_ids": chunk["passage_ids"],
        "references": chunk["references"],
        "pages": chunk["pages"],
        "starts_sentence": starts_sentence(text),
        "ends_sentence": ends_sentence(text),
        "text_head": text[:240],
        "text_tail": text[-120:],
    }


def select_chunk_samples(
    chunks: list[ChunkRecord], passages: list[PassageRecord]
) -> list[dict[str, Any]]:
    """Pick deterministic samples, including the first boundary problems."""
    passage_by_id = {str(passage["passage_id"]): passage for passage in passages}
    group_by_id = group_by_passage_id(passages)
    samples = [
        _sample("first", chunks[0]),
        _sample("middle", chunks[len(chunks) // 2]),
        _sample("last", chunks[-1]),
    ]
    finders = {
        "first_note_only": lambda kinds: kinds[0] and not kinds[1],
        "first_mixed_note_body": lambda kinds: kinds[0] and kinds[1],
        "first_cross_group": lambda kinds: len(kinds[2]) > 1,
    }

    for label, matches in finders.items():
        chunk = next(
            (
                chunk
                for chunk in chunks
                if matches(chunk_kinds(chunk, passage_by_id, group_by_id))
            ),
            None,
        )

        if chunk is not None:
            samples.append(_sample(label, chunk))

    return samples
