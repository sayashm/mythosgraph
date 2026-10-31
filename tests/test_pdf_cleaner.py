from collections import Counter

import pytest

from mythosgraph.ingestion.schema import PassageRecord
from mythosgraph.processing.pdf_cleaner import (
    FRAZER_SOURCE_ID,
    HEUMANN_SOURCE_ID,
    classify_pdf_page,
    clean_pdf_passages,
    normalize_pdf_text,
)


def make_passage(
    source_id: str,
    page: int,
    text: str,
    *,
    footnote: bool = False,
) -> PassageRecord:
    suffix = f"page:{page}:footnotes" if footnote else f"page:{page}"
    return {
        "schema_version": "1.0",
        "passage_id": f"{source_id}:{suffix}",
        "document_id": f"document:{source_id}",
        "source_id": source_id,
        "source_type": "pdf",
        "language": "en",
        "reference": f"PDF page {page}",
        "section": "footnotes" if footnote else None,
        "page": page,
        "text": text,
    }


def test_normalize_pdf_text_joins_line_break_hyphen_and_unicode_ligature():
    assert normalize_pdf_text("difﬁ-\ncult  text") == "difficult text"


def test_classify_heumann_page_ranges_and_blank_override():
    primary = classify_pdf_page(HEUMANN_SOURCE_ID, 9)
    glossary = classify_pdf_page(HEUMANN_SOURCE_ID, 39)
    blank = classify_pdf_page(HEUMANN_SOURCE_ID, 2, blank_pages={2})

    assert (primary.content_class, primary.action) == ("primary_text", "retain")
    assert (glossary.content_class, glossary.action) == ("glossary", "exclude")
    assert (blank.content_class, blank.quality) == ("blank", "no_text")


def test_classify_frazer_english_greek_and_scan_pages():
    english = classify_pdf_page(FRAZER_SOURCE_ID, 67)
    greek = classify_pdf_page(FRAZER_SOURCE_ID, 66)
    scan = classify_pdf_page(FRAZER_SOURCE_ID, 48)

    assert (english.language, english.action) == ("en", "retain")
    assert (greek.language, greek.quality, greek.action) == (
        "grc",
        "ocr_unreliable",
        "exclude",
    )
    assert (scan.content_class, scan.quality) == ("scan_noise", "unreadable_ocr")


def test_reviewed_page_policies_cover_both_documents_without_unknowns():
    heumann = [
        classify_pdf_page(
            HEUMANN_SOURCE_ID,
            page,
            blank_pages={2, 4},
            contentless_pages={51},
        )
        for page in range(1, 54)
    ]
    frazer = [
        classify_pdf_page(
            FRAZER_SOURCE_ID,
            page,
            blank_pages={2, 3, 6, 8, 9, 10, 64, 191, 358, 359, 468, 469, 470},
        )
        for page in range(1, 473)
    ]

    assert Counter(decision.action for decision in heumann) == {
        "retain": 30,
        "exclude": 23,
    }
    assert Counter(decision.action for decision in frazer) == {
        "retain": 199,
        "exclude": 273,
    }
    assert not any(
        decision.content_class == "unclassified" for decision in heumann + frazer
    )


def test_clean_pdf_passages_preserves_citations_and_reports_exclusions():
    passages = [
        make_passage(
            FRAZER_SOURCE_ID,
            67,
            "APOLLODORUS\n\nTHE LIBRARY\n\nA difﬁ-\ncult story.",
        ),
        make_passage(FRAZER_SOURCE_ID, 67, "17 VOL, I. Cc", footnote=True),
        make_passage(FRAZER_SOURCE_ID, 66, "OCR Greek source page."),
    ]

    result = clean_pdf_passages(
        passages,
        source_id=FRAZER_SOURCE_ID,
        total_pages=67,
    )

    assert len(result.passages) == 1
    passage = result.passages[0]
    assert passage["passage_id"] == f"{FRAZER_SOURCE_ID}:page:67"
    assert passage["reference"] == "PDF page 67"
    assert passage["page"] == 67
    assert passage["section"] == "primary_text"
    assert passage["text"] == "A difficult story."
    assert result.changed_text_passages == 1
    assert {excluded.passage_id for excluded in result.excluded_passages} == {
        f"{FRAZER_SOURCE_ID}:page:67:footnotes",
        f"{FRAZER_SOURCE_ID}:page:66",
    }


def test_clean_pdf_passages_rejects_unknown_policy():
    passages = [make_passage("unknown_pdf", 1, "Text")]

    with pytest.raises(
        ValueError,
        match="No PDF cleaning policy for source: unknown_pdf",
    ):
        clean_pdf_passages(passages, source_id="unknown_pdf", total_pages=1)
