from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf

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