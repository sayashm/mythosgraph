from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from mythosgraph.ingestion.schema import (
    Document,
    Passage,
    PassageRecord,
    Source,
    validate_passage_records,
)

_PAGE_LABEL_RE = re.compile(
    r"^(?:\d+|[ivxlcdm]+)$",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ExtractedPDFPage:
    pdf_page: int
    printed_page: str | None
    text: str
    footnotes: str


@dataclass(frozen=True, slots=True)
class PDFExtractionResult:
    pages: list[ExtractedPDFPage]
    blank_pages: list[int]
    total_pages: int


@dataclass(frozen=True, slots=True)
class PDFIngestionResult:
    passages: list[PassageRecord]
    blank_pages: list[int]
    contentless_pages: list[int]
    total_pages: int


def _normalize_text(text: str) -> str:
    """Collapse repeated whitespace while keeping readable text."""
    return " ".join(text.split())


def _text_blocks(page: pymupdf.Page) -> list[tuple]:
    """Return text blocks in reading order."""
    return [
        block
        for block in page.get_text("blocks", sort=True)
        if len(block) > 6 and block[6] == 0
    ]


def _footnote_boundary(page: pymupdf.Page) -> float | None:
    """
    Find the horizontal rule separating the body from footnotes.

    This PDF uses a short horizontal line above its footnotes.
    """
    page_height = page.rect.height
    page_width = page.rect.width
    candidates: list[float] = []

    for drawing in page.get_drawings():
        rect = drawing["rect"]

        is_lower_page = (
            page_height * 0.65
            <= rect.y0
            <= page_height * 0.90
        )
        is_thin_rule = rect.height <= 1.5
        is_long_enough = rect.width >= page_width * 0.20

        if is_lower_page and is_thin_rule and is_long_enough:
            candidates.append(rect.y0)

    return min(candidates) if candidates else None


def _repeated_headers(
    document: pymupdf.Document,
) -> set[str]:
    """Detect repeated running headers such as Hesiod and Theogony."""
    counts: Counter[str] = Counter()

    for page in document:
        header_limit = page.rect.height * 0.09

        for block in _text_blocks(page):
            text = _normalize_text(block[4])

            if text and block[3] <= header_limit:
                counts[text] += 1

    minimum_repetitions = 2 if len(document) < 20 else 3

    return {
        text
        for text, count in counts.items()
        if count >= minimum_repetitions
    }


def _document_for_pdf_source(source: Source) -> Document:
    if source.source_type != "pdf":
        raise ValueError(f"Expected a PDF source, got {source.source_type!r}")

    return Document.from_source(source)


def _page_reference(page: ExtractedPDFPage) -> str:
    reference = f"PDF page {page.pdf_page}"

    if page.printed_page is not None:
        reference += f" (printed page {page.printed_page})"

    return reference


def extract_pdf_pages(path: Path) -> PDFExtractionResult:
    """
    Extract page text and footnotes from a text-based PDF.

    Page numbers are one-based.

    pdf_page:
        The physical page number inside the PDF file.

    printed_page:
        The page number printed on the page, when one exists.
    """
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file: {path}")

    pages: list[ExtractedPDFPage] = []
    blank_pages: list[int] = []

    with pymupdf.open(path) as document:
        repeated_headers = _repeated_headers(document)

        for pdf_page, page in enumerate(document, start=1):
            raw_page_text = _normalize_text(page.get_text())

            if not raw_page_text:
                blank_pages.append(pdf_page)
                continue

            page_height = page.rect.height
            footnote_boundary = _footnote_boundary(page)

            body_blocks: list[str] = []
            footnote_blocks: list[str] = []
            printed_page: str | None = None

            for block in _text_blocks(page):
                _, y0, _, y1, raw_text = block[:5]
                text = _normalize_text(raw_text)

                if not text:
                    continue

                is_repeated_header = (
                    y1 <= page_height * 0.09
                    and text in repeated_headers
                )

                if is_repeated_header:
                    continue

                is_page_label = (
                    y0 >= page_height * 0.91
                    and _PAGE_LABEL_RE.fullmatch(text) is not None
                )

                if is_page_label:
                    printed_page = text
                    continue

                is_footnote = (
                    footnote_boundary is not None
                    and y0 > footnote_boundary + 1
                )

                if is_footnote:
                    footnote_blocks.append(text)
                else:
                    body_blocks.append(text)

            pages.append(
                ExtractedPDFPage(
                    pdf_page=pdf_page,
                    printed_page=printed_page,
                    text="\n\n".join(body_blocks),
                    footnotes="\n\n".join(footnote_blocks),
                )
            )

        return PDFExtractionResult(
            pages=pages,
            blank_pages=blank_pages,
            total_pages=len(document),
        )


def ingest_pdf(pdf_path: Path, source: Source) -> PDFIngestionResult:
    """Convert extracted PDF pages into canonical Passage records."""
    document = _document_for_pdf_source(source)
    extraction = extract_pdf_pages(pdf_path)
    passages: list[PassageRecord] = []
    contentless_pages: list[int] = []

    for page in extraction.pages:
        reference = _page_reference(page)
        has_body = bool(page.text.strip())
        has_footnotes = bool(page.footnotes.strip())

        if not has_body and not has_footnotes:
            contentless_pages.append(page.pdf_page)
            continue

        if has_body:
            passage = Passage.create(
                document,
                locator=f"page:{page.pdf_page}",
                reference=reference,
                page=page.pdf_page,
                text=page.text,
            )
            passages.append(passage.to_record())

        if has_footnotes:
            footnote_passage = Passage.create(
                document,
                locator=f"page:{page.pdf_page}:footnotes",
                reference=f"{reference} footnotes",
                section="footnotes",
                page=page.pdf_page,
                text=page.footnotes,
            )
            passages.append(footnote_passage.to_record())

    validate_passage_records(passages, expected_source_id=source.source_id)

    return PDFIngestionResult(
        passages=passages,
        blank_pages=extraction.blank_pages,
        contentless_pages=contentless_pages,
        total_pages=extraction.total_pages,
    )
