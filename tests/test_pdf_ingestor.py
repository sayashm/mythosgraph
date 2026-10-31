from pathlib import Path

import pytest

from mythosgraph.ingestion.pdf_ingestor import extract_pdf_pages

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = (
    PROJECT_ROOT
    / "data/raw/pdf/hesiod_theogony_heumann_2021.pdf"
)


@pytest.mark.skipif(
    not PDF_PATH.exists(),
    reason="The source PDF is not available locally.",
)
def test_extract_heumann_theogony_pdf():
    result = extract_pdf_pages(PDF_PATH)

    assert result.total_pages == 53
    assert result.blank_pages == [2, 4]
    assert len(result.pages) == 51

    page = next(
        page for page in result.pages
        if page.pdf_page == 10
    )

    assert page.printed_page == "6"
    assert "Mnemosyne" in page.text
    assert "Ouranos = Sky or Heavens" in page.footnotes