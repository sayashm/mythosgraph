from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Callable, Container, Mapping
from dataclasses import asdict, dataclass
from typing import Any, cast

from mythosgraph.ingestion.schema import PassageRecord, validate_passage_records

CHUNK_SCHEMA_VERSION = "1.0"
SPAN_SEPARATOR = "\n\n"
FIXED_SIZE = "fixed_size"
RECURSIVE = "recursive"
SECTION_AWARE = "section_aware"
STRATEGIES = (FIXED_SIZE, RECURSIVE, SECTION_AWARE)

ChunkRecord = dict[str, Any]

_WORD_RE = re.compile(r"\S+")
_BLOCK_RE = re.compile(r"\n\s*\n")
_LINE_RE = re.compile(r"\n")
_SENTENCE_END_RE = re.compile(r"[.!?]+[\"'”’)\]]*")
_OPENERS = "\"'“‘(["
_CLOSERS = "\"'”’)]"
_DOTTED_SECTION_RE = re.compile(r"\d+(?:\.\d+[a-z]?)+")

# Lowercased tokens that end with a period without ending a sentence. Most are
# classical citation abbreviations used in the Frazer notes.
_ABBREVIATIONS = frozenset(
    {
        "aen", "aesch", "ap", "apollod", "arg", "argon", "astr", "athen",
        "bk", "c", "ca", "callim", "carm", "cf", "ch", "chap", "cit", "comp", "diod",
        "dionys", "e.g", "ecl", "ed", "edd", "eur", "fab", "fast", "ff", "fr",
        "frag", "georg", "hes", "hom", "hor", "hyg", "i.e", "ib", "ibid", "id", "il",
        "isthm", "lact", "lib", "ll", "lyc", "lycophr", "met", "mr", "mrs",
        "myth", "nem", "no", "nonn", "od", "ol", "op", "ov", "p", "paus",
        "pind", "plut", "pp", "pyth", "quint", "rhod", "s.v", "schol", "serv",
        "sic", "smyrn", "soph", "sqq", "st", "stat", "strab", "th", "theb",
        "theocr", "tzetz", "vat", "verg", "virg", "viz", "vol", "vs",
    }
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class ChunkingConfig:
    """Settings shared by every strategy so the comparison uses one budget."""

    max_words: int = 160
    overlap_words: int = 32

    def __post_init__(self) -> None:
        if self.max_words < 1:
            raise ValueError("max_words must be a positive integer")
        if not 0 <= self.overlap_words < self.max_words:
            raise ValueError("overlap_words must be in [0, max_words)")

    def to_record(self) -> dict[str, int]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class _Piece:
    passage_index: int
    start: int
    end: int
    words: int


def count_words(text: str) -> int:
    return len(_WORD_RE.findall(text))


def _structural_group(passage: PassageRecord, passage_ids: Container[str]) -> str:
    """Return the unit a citation-safe chunk must not cross, before continuation.

    Notes share a group only with other notes on the same parent passage.
    """
    section = passage["section"]

    if section == "footnotes":
        parent, _, _ = str(passage["passage_id"]).rpartition(":note:")
        return f"notes:{parent if parent in passage_ids else passage['passage_id']}"
    if passage["page"] is not None:
        return f"page:{passage['page']}"
    if isinstance(section, str) and _DOTTED_SECTION_RE.fullmatch(section):
        return f"section:{section.rsplit('.', 1)[0]}"
    return "body"


def is_note(passage: PassageRecord) -> bool:
    return passage["section"] == "footnotes"


def page_continuations(passages: list[PassageRecord]) -> set[int]:
    """Indices of PDF body passages that continue the previous body page.

    A page continues when the previous body page does not end a sentence and
    this page starts in lowercase, i.e. one sentence runs across the break.
    """
    continuations: set[int] = set()
    previous: int | None = None

    for index, passage in enumerate(passages):
        if is_note(passage) or passage["page"] is None:
            continue
        if (
            previous is not None
            and not ends_sentence(str(passages[previous]["text"]))
            and not starts_sentence(str(passage["text"]))
        ):
            continuations.add(index)

        previous = index

    return continuations


def structural_groups(passages: list[PassageRecord]) -> list[str]:
    """Return one source's group key per passage, joining continued PDF pages."""
    passage_ids = {str(passage["passage_id"]) for passage in passages}
    groups = [_structural_group(passage, passage_ids) for passage in passages]
    continuations = page_continuations(passages)
    previous_body: int | None = None

    for index, passage in enumerate(passages):
        if is_note(passage) or passage["page"] is None:
            continue
        if index in continuations and previous_body is not None:
            groups[index] = groups[previous_body]

        previous_body = index

    return groups


def content_kind(passages: list[PassageRecord]) -> str:
    notes = {is_note(passage) for passage in passages}
    return "mixed" if len(notes) > 1 else ("note" if notes == {True} else "body")


def _trim(text: str, start: int, end: int) -> tuple[int, int]:
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def _segments(text: str, start: int, end: int, cuts: list[int]) -> list[tuple]:
    segments: list[tuple[int, int]] = []
    position = start

    for cut in [*cuts, end]:
        segment = _trim(text, position, cut)

        if segment[0] < segment[1]:
            segments.append(segment)

        position = cut

    return segments


def _is_abbreviation(text: str, punctuation_start: int) -> bool:
    token_start = punctuation_start

    while token_start > 0 and not text[token_start - 1].isspace():
        token_start -= 1

    token = text[token_start:punctuation_start].lstrip(_OPENERS).lower()
    return len(token) == 1 or token in _ABBREVIATIONS


def sentence_boundaries(text: str, start: int = 0, end: int | None = None) -> list:
    """Return offsets just after each sentence-final punctuation run."""
    end = len(text) if end is None else end
    boundaries: list[int] = []

    for match in _SENTENCE_END_RE.finditer(text, start, end):
        position = match.end()
        following = position

        while following < end and text[following].isspace():
            following += 1
        if following == position or following == end:
            continue
        while following < end and text[following] in _OPENERS:
            following += 1
        if following == end or not text[following].isupper():
            continue
        if match.group().startswith(".") and _is_abbreviation(text, match.start()):
            continue

        boundaries.append(position)

    return boundaries


def ends_sentence(text: str) -> bool:
    stripped = text.rstrip().rstrip(_CLOSERS)
    return stripped.endswith((".", "!", "?"))


def starts_sentence(text: str) -> bool:
    first_letter = next((character for character in text if character.isalpha()), "")
    return not first_letter.islower()


def _word_pieces(
    text: str, passage_index: int, start: int, end: int, max_words: int
) -> list[_Piece]:
    words = [match.span() for match in _WORD_RE.finditer(text, start, end)]
    return [
        _Piece(
            passage_index,
            words[index][0],
            words[min(index + max_words, len(words)) - 1][1],
            min(max_words, len(words) - index),
        )
        for index in range(0, len(words), max_words)
    ]


def _piece(text: str, passage_index: int, start: int, end: int) -> _Piece:
    return _Piece(passage_index, start, end, count_words(text[start:end]))


def _build_chunk(
    passages: list[PassageRecord], pieces: list[_Piece], strategy: str
) -> ChunkRecord:
    spans: list[list[int]] = []

    for piece in pieces:
        if spans and spans[-1][0] == piece.passage_index:
            spans[-1][2] = piece.end
        else:
            spans.append([piece.passage_index, piece.start, piece.end])

    texts = [str(passages[index]["text"])[start:end] for index, start, end in spans]
    span_passages = [passages[index] for index, _, _ in spans]
    first = span_passages[0]
    text = SPAN_SEPARATOR.join(texts)

    def unique(field: str) -> list:
        values = [passage[field] for passage in span_passages]
        return list(dict.fromkeys(value for value in values if value is not None))

    return {
        "chunk_schema_version": CHUNK_SCHEMA_VERSION,
        "chunk_id": f"{first['passage_id']}:chunk:{strategy}:{spans[0][1]}",
        "strategy": strategy,
        "source_id": first["source_id"],
        "document_id": first["document_id"],
        "source_type": first["source_type"],
        "language": first["language"],
        "content_kind": content_kind(span_passages),
        "passage_ids": unique("passage_id"),
        "spans": [
            {"passage_id": passages[index]["passage_id"], "start": start, "end": end}
            for index, start, end in spans
        ],
        "references": unique("reference"),
        "sections": unique("section"),
        "pages": unique("page"),
        "word_count": count_words(text),
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "text": text,
    }


def _pack(pieces: list[_Piece], max_words: int) -> list[list[_Piece]]:
    """Greedily pack ordered pieces up to the word budget."""
    chunks: list[list[_Piece]] = []
    current: list[_Piece] = []
    current_words = 0

    for piece in pieces:
        if current and current_words + piece.words > max_words:
            chunks.append(current)
            current, current_words = [], 0

        current.append(piece)
        current_words += piece.words

    if current:
        chunks.append(current)

    return chunks


def _pack_balanced(
    pieces: list[_Piece], max_words: int, glued: Container[int] = ()
) -> list[list[_Piece]]:
    """Partition ordered pieces minimizing the squared unused budget per chunk.

    Each extra chunk adds cost, so the partition uses few chunks and spreads
    words evenly instead of leaving a short tail fragment. No chunk may start
    at a piece index in ``glued``; if that is infeasible the glue is dropped.
    """
    best_cost = [0.0] + [math.inf] * len(pieces)
    best_start = [0] * (len(pieces) + 1)

    for end in range(1, len(pieces) + 1):
        if end < len(pieces) and end in glued:
            continue

        words = 0

        for start in range(end - 1, -1, -1):
            words += pieces[start].words

            if words > max_words:
                break

            cost = best_cost[start] + (max_words - words) ** 2

            if cost < best_cost[end]:
                best_cost[end], best_start[end] = cost, start

    if glued and math.isinf(best_cost[-1]):
        return _pack_balanced(pieces, max_words)

    chunks: list[list[_Piece]] = []
    end = len(pieces)

    while end > 0:
        chunks.append(pieces[best_start[end] : end])
        end = best_start[end]

    return chunks[::-1]


def _fixed_size(passages: list[PassageRecord], config: ChunkingConfig):
    """Slide a word window over the whole document, ignoring structure."""
    stream = [
        _Piece(index, *match.span(), 1)
        for index, passage in enumerate(passages)
        for match in _WORD_RE.finditer(str(passage["text"]))
    ]
    step = config.max_words - config.overlap_words
    chunks: list[list[_Piece]] = []
    start = 0

    while stream:
        chunks.append(stream[start : start + config.max_words])

        if start + config.max_words >= len(stream):
            break

        start += step

    return chunks


def _recursive_split(
    text: str, passage_index: int, start: int, end: int, level: int, max_words: int
) -> list[_Piece]:
    if count_words(text[start:end]) <= max_words:
        return [_piece(text, passage_index, start, end)]

    splitters: list[Callable[[], list[int]]] = [
        lambda: [m.start() for m in _BLOCK_RE.finditer(text, start, end)],
        lambda: [m.start() for m in _LINE_RE.finditer(text, start, end)],
        lambda: sentence_boundaries(text, start, end),
    ]

    if level >= len(splitters):
        return _word_pieces(text, passage_index, start, end, max_words)

    segments = _segments(text, start, end, splitters[level]())

    if len(segments) <= 1:
        return _recursive_split(text, passage_index, start, end, level + 1, max_words)

    return [
        piece
        for segment_start, segment_end in segments
        for piece in _recursive_split(
            text, passage_index, segment_start, segment_end, level + 1, max_words
        )
    ]


def _recursive(passages: list[PassageRecord], config: ChunkingConfig):
    """Split at block, line, sentence, then word level; merge to the budget."""
    pieces: list[_Piece] = []

    for index, passage in enumerate(passages):
        text = str(passage["text"])
        start, end = _trim(text, 0, len(text))
        pieces.extend(_recursive_split(text, index, start, end, 0, config.max_words))

    return _pack(pieces, config.max_words)


def _sentence_pieces(text: str, passage_index: int, max_words: int) -> list[_Piece]:
    start, end = _trim(text, 0, len(text))
    pieces: list[_Piece] = []

    for sentence_start, sentence_end in _segments(
        text, start, end, sentence_boundaries(text, start, end)
    ):
        piece = _piece(text, passage_index, sentence_start, sentence_end)

        if piece.words > max_words:
            pieces.extend(
                _word_pieces(
                    text, passage_index, sentence_start, sentence_end, max_words
                )
            )
        else:
            pieces.append(piece)

    return pieces


def _section_aware(passages: list[PassageRecord], config: ChunkingConfig):
    """Pack sentences inside one structural group; notes never join body text.

    A sentence cut by a PDF page break is kept in one chunk across both pages.
    """
    continuations = page_continuations(passages)
    groups: dict[str, list[int]] = {}

    for index, group in enumerate(structural_groups(passages)):
        groups.setdefault(group, []).append(index)

    chunks: list[list[_Piece]] = []

    for indices in groups.values():
        pieces: list[_Piece] = []
        glued: set[int] = set()

        for index in indices:
            passage_pieces = _sentence_pieces(
                str(passages[index]["text"]), index, config.max_words
            )

            if (
                index in continuations
                and pieces
                and pieces[-1].words + passage_pieces[0].words <= config.max_words
            ):
                glued.add(len(pieces))

            pieces.extend(passage_pieces)

        chunks.extend(_pack_balanced(pieces, config.max_words, glued))

    chunks.sort(key=lambda pieces: (pieces[0].passage_index, pieces[0].start))
    return chunks


_STRATEGY_FUNCTIONS = {
    FIXED_SIZE: _fixed_size,
    RECURSIVE: _recursive,
    SECTION_AWARE: _section_aware,
}


def chunk_passages(
    passages: list[PassageRecord],
    strategy: str,
    config: ChunkingConfig | None = None,
) -> list[ChunkRecord]:
    """Chunk one source's passages; every chunk keeps passage offsets."""
    config = config or ChunkingConfig()

    try:
        strategy_function = _STRATEGY_FUNCTIONS[strategy]
    except KeyError as error:
        raise ValueError(f"Unknown chunking strategy: {strategy}") from error

    if not passages:
        raise ValueError("Cannot chunk an empty passage list")

    validate_passage_records(passages, expected_source_id=str(passages[0]["source_id"]))
    chunks = [
        _build_chunk(passages, pieces, strategy)
        for pieces in strategy_function(passages, config)
    ]
    validate_chunks(chunks, passages, config)
    return chunks


def validate_chunks(
    chunks: list[ChunkRecord],
    passages: list[PassageRecord],
    config: ChunkingConfig,
) -> None:
    """Check citation round-trip, metadata, budget, and full passage coverage."""
    passage_by_id = {str(passage["passage_id"]): passage for passage in passages}
    covered: dict[str, list[tuple[int, int]]] = {key: [] for key in passage_by_id}
    chunk_ids: set[str] = set()

    for chunk in chunks:
        chunk_id = chunk["chunk_id"]

        if chunk_id in chunk_ids:
            raise ValueError(f"Duplicate chunk_id: {chunk_id}")
        chunk_ids.add(chunk_id)

        if chunk["chunk_schema_version"] != CHUNK_SCHEMA_VERSION:
            raise ValueError(f"Unsupported chunk schema: {chunk_id}")
        if not chunk["spans"]:
            raise ValueError(f"Chunk has no spans: {chunk_id}")

        texts: list[str] = []

        for span in chunk["spans"]:
            passage = passage_by_id.get(span["passage_id"])

            if passage is None:
                raise ValueError(f"Chunk span references unknown passage: {chunk_id}")

            text = str(passage["text"])

            if not 0 <= span["start"] < span["end"] <= len(text):
                raise ValueError(f"Chunk span offsets are out of range: {chunk_id}")

            texts.append(text[span["start"] : span["end"]])
            covered[span["passage_id"]].append((span["start"], span["end"]))

            for field in ("source_id", "document_id", "source_type", "language"):
                if chunk[field] != passage[field]:
                    raise ValueError(
                        f"Chunk {field} does not match passage: {chunk_id}"
                    )

        span_ids = list(dict.fromkeys(span["passage_id"] for span in chunk["spans"]))

        if chunk["passage_ids"] != span_ids:
            raise ValueError(f"Chunk passage_ids do not match spans: {chunk_id}")
        if chunk["text"] != SPAN_SEPARATOR.join(texts):
            raise ValueError(f"Chunk text does not match its spans: {chunk_id}")
        if chunk["content_kind"] != content_kind(
            [passage_by_id[passage_id] for passage_id in span_ids]
        ):
            raise ValueError(f"Chunk content_kind is wrong: {chunk_id}")
        if (
            chunk["text_sha256"]
            != hashlib.sha256(chunk["text"].encode("utf-8")).hexdigest()
        ):
            raise ValueError(f"Chunk text_sha256 is wrong: {chunk_id}")
        if not 0 < chunk["word_count"] <= config.max_words:
            raise ValueError(f"Chunk word_count is outside the budget: {chunk_id}")
        if chunk["word_count"] != count_words(chunk["text"]):
            raise ValueError(f"Chunk word_count is wrong: {chunk_id}")

    for passage_id, intervals in covered.items():
        text = str(passage_by_id[passage_id]["text"])

        for match in _WORD_RE.finditer(text):
            if not any(
                start <= match.start() and match.end() <= end
                for start, end in intervals
            ):
                raise ValueError(f"Passage text is not fully covered: {passage_id}")


def group_by_passage_id(passages: list[PassageRecord]) -> dict[str, str]:
    """Map passage IDs to source-qualified structural groups for any corpus."""
    by_source: dict[str, list[PassageRecord]] = {}

    for passage in passages:
        by_source.setdefault(str(passage["source_id"]), []).append(passage)

    return {
        str(passage["passage_id"]): f"{source_id}|{group}"
        for source_id, source_passages in by_source.items()
        for passage, group in zip(source_passages, structural_groups(source_passages))
    }


def chunk_kinds(
    chunk: ChunkRecord,
    passage_by_id: Mapping[str, PassageRecord],
    group_by_id: Mapping[str, str],
):
    """Return (has_note, has_body, structural group set) for one chunk."""
    span_passages = [
        cast(PassageRecord, passage_by_id[passage_id])
        for passage_id in chunk["passage_ids"]
    ]
    return (
        any(is_note(passage) for passage in span_passages),
        any(not is_note(passage) for passage in span_passages),
        {group_by_id[str(passage["passage_id"])] for passage in span_passages},
    )
