from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from typing import Any

from mythosgraph.ingestion.schema import PassageRecord, validate_passage_records

HEUMANN_SOURCE_ID = "hesiod_theogony_heumann_2021_pdf"
FRAZER_SOURCE_ID = "pseudo_apollodorus_library_frazer_1921_vol1_pdf"

_LINE_BREAK_HYPHEN_RE = re.compile(r"(?<=[A-Za-z])-[ \t]*\r?\n[ \t]*(?=[a-z])")
_BLOCK_SEPARATOR_RE = re.compile(r"\n\s*\n")

_ARTIFACT_BLOCK_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    HEUMANN_SOURCE_ID: (re.compile(r"^Theogony$", re.IGNORECASE),),
    FRAZER_SOURCE_ID: (
        re.compile(r"^APOLLODORUS$", re.IGNORECASE),
        re.compile(r"^THE LIBRARY(?:\s*,.*)?$", re.IGNORECASE),
        re.compile(r"^\d+\s+VOL[,.]?\s*I[,.]?(?:\s+[A-Za-z]+)?$", re.IGNORECASE),
    ),
}


@dataclass(frozen=True, slots=True)
class PDFPageDecision:
    page: int
    content_class: str
    language: str
    quality: str
    action: str
    reason: str

    def to_record(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ExcludedPassage:
    passage_id: str
    page: int
    reason: str

    def to_record(self) -> dict[str, str | int]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class PDFCleaningResult:
    passages: list[PassageRecord]
    page_decisions: list[PDFPageDecision]
    excluded_passages: list[ExcludedPassage]
    changed_text_passages: int


def normalize_pdf_text(text: str) -> str:
    """Normalize Unicode and whitespace and join words split at a line break."""
    normalized = unicodedata.normalize("NFKC", text).replace("\u00ad", "")
    normalized = _LINE_BREAK_HYPHEN_RE.sub("", normalized)
    return " ".join(normalized.split())


def _decision(
    page: int,
    content_class: str,
    language: str,
    quality: str,
    action: str,
    reason: str,
) -> PDFPageDecision:
    return PDFPageDecision(
        page=page,
        content_class=content_class,
        language=language,
        quality=quality,
        action=action,
        reason=reason,
    )


def _classify_heumann_page(page: int) -> PDFPageDecision:
    if 9 <= page <= 38:
        return _decision(
            page,
            "primary_text",
            "en",
            "usable",
            "retain",
            "English translation of the Theogony",
        )
    if 1 <= page <= 8:
        return _decision(
            page,
            "front_matter",
            "en",
            "usable",
            "exclude",
            "title, license, contents, or introduction",
        )
    if 39 <= page <= 50:
        return _decision(
            page,
            "glossary",
            "en",
            "usable",
            "exclude",
            "supplementary glossary, not the primary text",
        )
    if 52 <= page <= 53:
        return _decision(
            page,
            "study_questions",
            "en",
            "usable",
            "exclude",
            "supplementary study questions, not the primary text",
        )
    return _decision(
        page,
        "unclassified",
        "unknown",
        "needs_review",
        "exclude",
        "page is outside the reviewed source-specific ranges",
    )


def _classify_frazer_page(page: int) -> PDFPageDecision:
    if page in {1, 4, 48, 190, 471, 472}:
        return _decision(
            page,
            "scan_noise",
            "unknown",
            "unreadable_ocr",
            "exclude",
            "scanner artifact or library-card page",
        )
    if 67 <= page <= 467 and page % 2 == 1:
        return _decision(
            page,
            "primary_text",
            "en",
            "usable_with_ocr_noise",
            "retain",
            "English translation page in the bilingual edition",
        )
    if 66 <= page <= 466 and page % 2 == 0:
        return _decision(
            page,
            "source_text",
            "grc",
            "ocr_unreliable",
            "exclude",
            "Greek page; its text layer maps Greek glyphs unreliably",
        )
    if 13 <= page <= 47:
        return _decision(
            page,
            "introduction",
            "en",
            "usable_with_ocr_noise",
            "exclude",
            "editorial introduction, not the primary text",
        )
    if 49 <= page <= 63:
        return _decision(
            page,
            "summary",
            "en",
            "usable_with_ocr_noise",
            "exclude",
            "editorial summary, not the primary text",
        )
    if 1 <= page <= 12 or page == 65:
        return _decision(
            page,
            "front_matter",
            "en",
            "usable_with_ocr_noise",
            "exclude",
            "title, publication, contents, or errata page",
        )
    if 468 <= page <= 472:
        return _decision(
            page,
            "back_matter",
            "unknown",
            "unreadable_ocr",
            "exclude",
            "blank or library back matter",
        )
    return _decision(
        page,
        "unclassified",
        "unknown",
        "needs_review",
        "exclude",
        "page is outside the reviewed source-specific ranges",
    )


def classify_pdf_page(
    source_id: str,
    page: int,
    *,
    blank_pages: set[int] | None = None,
    contentless_pages: set[int] | None = None,
) -> PDFPageDecision:
    """Classify one physical PDF page using the reviewed source policy."""
    if page < 1:
        raise ValueError("PDF page must be a positive integer")

    if page in (blank_pages or set()):
        return _decision(
            page,
            "blank",
            "unknown",
            "no_text",
            "exclude",
            "source page has no extractable text",
        )

    if page in (contentless_pages or set()):
        return _decision(
            page,
            "contentless",
            "unknown",
            "no_text",
            "exclude",
            "only a removed header or footer was detected",
        )

    classifiers = {
        HEUMANN_SOURCE_ID: _classify_heumann_page,
        FRAZER_SOURCE_ID: _classify_frazer_page,
    }

    try:
        classifier = classifiers[source_id]
    except KeyError as error:
        raise ValueError(f"No PDF cleaning policy for source: {source_id}") from error

    return classifier(page)


def _clean_passage_text(text: str, source_id: str) -> str:
    patterns = _ARTIFACT_BLOCK_PATTERNS[source_id]
    cleaned_blocks: list[str] = []

    for raw_block in _BLOCK_SEPARATOR_RE.split(text):
        block = normalize_pdf_text(raw_block)

        if not block or any(pattern.fullmatch(block) for pattern in patterns):
            continue

        cleaned_blocks.append(block)

    return "\n\n".join(cleaned_blocks)


def clean_pdf_passages(
    passages: list[PassageRecord],
    *,
    source_id: str,
    total_pages: int,
    blank_pages: list[int] | None = None,
    contentless_pages: list[int] | None = None,
) -> PDFCleaningResult:
    """Create a citation-preserving primary-text view of one reviewed PDF."""
    if total_pages < 1:
        raise ValueError("PDF total_pages must be a positive integer")

    validate_passage_records(passages, expected_source_id=source_id)
    blank_page_set = set(blank_pages or [])
    contentless_page_set = set(contentless_pages or [])

    if blank_page_set & contentless_page_set:
        raise ValueError("A PDF page cannot be both blank and contentless")

    page_decisions = [
        classify_pdf_page(
            source_id,
            page,
            blank_pages=blank_page_set,
            contentless_pages=contentless_page_set,
        )
        for page in range(1, total_pages + 1)
    ]
    decision_by_page = {decision.page: decision for decision in page_decisions}
    cleaned_passages: list[PassageRecord] = []
    excluded_passages: list[ExcludedPassage] = []
    changed_text_passages = 0

    for passage in passages:
        page_value = passage["page"]

        if not isinstance(page_value, int) or not 1 <= page_value <= total_pages:
            raise ValueError("Every PDF passage must reference a valid physical page")

        decision = decision_by_page[page_value]
        passage_id = str(passage["passage_id"])

        if decision.action != "retain":
            excluded_passages.append(
                ExcludedPassage(passage_id, page_value, decision.reason)
            )
            continue

        original_text = str(passage["text"])
        cleaned_text = _clean_passage_text(original_text, source_id)

        if not cleaned_text:
            excluded_passages.append(
                ExcludedPassage(
                    passage_id,
                    page_value,
                    "passage contained only a running header or footer artifact",
                )
            )
            continue

        cleaned = dict(passage)
        cleaned["text"] = cleaned_text

        if passage["section"] != "footnotes":
            cleaned["section"] = "primary_text"

        if cleaned_text != original_text:
            changed_text_passages += 1

        cleaned_passages.append(cleaned)

    if not cleaned_passages:
        raise ValueError("PDF cleaning removed every passage")

    validate_passage_records(cleaned_passages, expected_source_id=source_id)

    return PDFCleaningResult(
        passages=cleaned_passages,
        page_decisions=page_decisions,
        excluded_passages=excluded_passages,
        changed_text_passages=changed_text_passages,
    )
