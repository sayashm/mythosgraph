from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from mythosgraph.ingestion.schema import (
    Document,
    Passage,
    PassageRecord,
    Source,
    validate_passage_records,
)

_WORK_HEADING_RE = re.compile(r"^THE THEOGONY\s*$", re.MULTILINE)
_NEXT_WORK_HEADING_RE = re.compile(
    r"^THE CATALOGUES OF WOMEN AND EOIAE\d*\s*$",
    re.MULTILINE,
)
_LINE_RANGE_RE = re.compile(
    r"^\(ll?\.?\s+(?P<start>\d+[a-z]?)-(?P<end>\d+[a-z]?)\)\s*",
    re.MULTILINE,
)
_NOTE_REFERENCE_RE = re.compile(r"(?<!\d)(16\d{2})(?!\d)")
_ENDNOTES_HEADING_RE = re.compile(r"^ENDNOTES\s*$", re.MULTILINE)
_ENDNOTE_RE = re.compile(
    r"^(?P<note_id>\d{4}) \(return\) \[\s*(?P<text>.*?)\]\s*"
    r"(?=^\d{4} \(return\)|\Z)",
    re.MULTILINE | re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class TXTIngestionResult:
    passages: list[PassageRecord]
    target_work: str
    body_passages: int
    footnote_passages: int
    referenced_note_ids: list[str]


def _normalize_text(text: str) -> str:
    return " ".join(text.split())


def _document_for_txt_source(source: Source) -> Document:
    if source.source_type != "txt":
        raise ValueError(f"Expected a TXT source, got {source.source_type!r}")

    return Document.from_source(source)


def _extract_theogony_section(text: str) -> str:
    start_match = _WORK_HEADING_RE.search(text)

    if start_match is None:
        raise ValueError("Could not find the Theogony heading in the TXT source")

    remaining_text = text[start_match.end() :]
    end_match = _NEXT_WORK_HEADING_RE.search(remaining_text)

    if end_match is None:
        raise ValueError("Could not find the heading after Theogony")

    return remaining_text[: end_match.start()]


def _extract_endnotes(text: str) -> dict[str, str]:
    heading_match = _ENDNOTES_HEADING_RE.search(text)

    if heading_match is None:
        raise ValueError("Could not find the ENDNOTES section")

    endnotes_text = text[heading_match.end() :]
    return {
        match.group("note_id"): _normalize_text(match.group("text"))
        for match in _ENDNOTE_RE.finditer(endnotes_text)
    }


def _create_body_passages(
    section_text: str,
    document: Document,
) -> list[PassageRecord]:
    markers = list(_LINE_RANGE_RE.finditer(section_text))

    if not markers:
        raise ValueError("The Theogony section contains no line-range markers")

    passages: list[PassageRecord] = []

    for index, marker in enumerate(markers):
        text_end = (
            markers[index + 1].start()
            if index + 1 < len(markers)
            else len(section_text)
        )
        passage_text = _normalize_text(section_text[marker.end() : text_end])
        line_range = f"{marker.group('start')}-{marker.group('end')}"

        if not passage_text:
            raise ValueError(f"Theogony lines {line_range} contain no text")

        passage = Passage.create(
            document,
            locator=f"theogony:{line_range}",
            reference=f"Theogony lines {line_range}",
            section=line_range,
            text=passage_text,
        )
        passages.append(passage.to_record())

    return passages


def _create_footnote_passages(
    full_text: str,
    section_text: str,
    document: Document,
) -> tuple[list[PassageRecord], list[str]]:
    referenced_note_ids = sorted(
        set(_NOTE_REFERENCE_RE.findall(section_text)),
        key=int,
    )
    endnotes = _extract_endnotes(full_text)
    missing_note_ids = [
        note_id for note_id in referenced_note_ids if note_id not in endnotes
    ]

    if missing_note_ids:
        missing = ", ".join(missing_note_ids)
        raise ValueError(f"Missing Theogony endnotes: {missing}")

    passages = [
        Passage.create(
            document,
            locator=f"theogony:note:{note_id}",
            reference=f"Theogony note {note_id}",
            section="footnotes",
            text=endnotes[note_id],
        ).to_record()
        for note_id in referenced_note_ids
    ]

    return passages, referenced_note_ids


def ingest_theogony_txt(txt_path: Path, source: Source) -> TXTIngestionResult:
    """Extract only Theogony and its referenced endnotes from the collection."""
    if not txt_path.is_file():
        raise FileNotFoundError(f"TXT file not found: {txt_path}")
    if txt_path.suffix.lower() != ".txt":
        raise ValueError(f"Expected a .txt file: {txt_path}")

    document = _document_for_txt_source(source)
    full_text = txt_path.read_text(encoding="utf-8")
    section_text = _extract_theogony_section(full_text)
    body_passages = _create_body_passages(section_text, document)
    footnote_passages, referenced_note_ids = _create_footnote_passages(
        full_text,
        section_text,
        document,
    )
    passages = body_passages + footnote_passages

    validate_passage_records(passages, expected_source_id=source.source_id)

    return TXTIngestionResult(
        passages=passages,
        target_work="Theogony",
        body_passages=len(body_passages),
        footnote_passages=len(footnote_passages),
        referenced_note_ids=referenced_note_ids,
    )
