from dataclasses import replace
from pathlib import Path

import pymupdf
import pytest

from mythosgraph.ingestion.pdf_ingestor import extract_pdf_pages, ingest_pdf
from mythosgraph.ingestion.schema import Source

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = PROJECT_ROOT / "data/raw/pdf/hesiod_theogony_heumann_2021.pdf"


def make_pdf_source(file_path: str) -> Source:
    return Source(
        source_id="test_pdf_source",
        file_path=file_path,
        source_type="pdf",
        language="en",
        source_url="https://example.com/source",
        download_url="https://example.com/source.pdf",
        download_date="2026-10-31",
        download_date_basis="test_fixture",
        local_file_birth_time="2026-10-31T12:00:00+01:00",
        upstream_revision="test-revision",
        upstream_revision_type="test",
        provenance_verified_at="2026-10-31",
        sha256="0" * 64,
        license_status="test_only",
        redistribution_status="test_only",
    )


def write_pdf_fixture(path: Path) -> None:
    with pymupdf.open() as document:
        first_page = document.new_page(width=432, height=648)
        first_page.insert_text((197, 42), "Theogony", fontsize=10)
        first_page.insert_text((54, 100), "First body passage: café.", fontsize=10)
        first_page.insert_text((54, 575), "1 A synthetic footnote.", fontsize=7)
        first_page.insert_text((210, 615), "1", fontsize=9)

        document.new_page(width=432, height=648)

        third_page = document.new_page(width=432, height=648)
        third_page.insert_text((197, 42), "Theogony", fontsize=10)
        third_page.insert_text((54, 100), "Second body passage.", fontsize=10)
        third_page.insert_text((210, 615), "2", fontsize=9)

        document.save(path)


@pytest.mark.skipif(
    not PDF_PATH.exists(),
    reason="The source PDF is not available locally.",
)
def test_extract_heumann_theogony_pdf():
    result = extract_pdf_pages(PDF_PATH)

    assert result.total_pages == 53
    assert result.blank_pages == [2, 4]
    assert len(result.pages) == 51

    page = next(page for page in result.pages if page.pdf_page == 10)

    assert page.printed_page == "6"
    assert "Mnemosyne" in page.text
    assert "Ouranos = Sky or Heavens" in page.footnotes


def test_ingest_pdf_creates_body_and_footnote_passages(tmp_path: Path):
    pdf_path = tmp_path / "fixture.pdf"
    write_pdf_fixture(pdf_path)
    source = make_pdf_source(str(pdf_path))

    result = ingest_pdf(pdf_path, source)

    assert result.total_pages == 3
    assert result.blank_pages == [2]
    assert result.contentless_pages == []
    assert [passage["passage_id"] for passage in result.passages] == [
        "test_pdf_source:page:1",
        "test_pdf_source:page:1:footnotes",
        "test_pdf_source:page:3",
    ]

    body, footnotes, second_body = result.passages

    assert body["reference"] == "PDF page 1 (printed page 1)"
    assert body["page"] == 1
    assert body["text"] == "First body passage: café."
    assert footnotes["section"] == "footnotes"
    assert footnotes["page"] == 1
    assert footnotes["text"] == "1 A synthetic footnote."
    assert second_body["reference"] == "PDF page 3 (printed page 2)"


def test_ingest_pdf_rejects_corrupt_file(tmp_path: Path):
    pdf_path = tmp_path / "corrupt.pdf"
    pdf_path.write_bytes(b"This is not a valid PDF file.")
    source = make_pdf_source(str(pdf_path))

    with pytest.raises(pymupdf.FileDataError):
        ingest_pdf(pdf_path, source)


def test_ingest_pdf_rejects_missing_file(tmp_path: Path):
    pdf_path = tmp_path / "missing.pdf"
    source = make_pdf_source(str(pdf_path))

    with pytest.raises(FileNotFoundError):
        ingest_pdf(pdf_path, source)


def test_ingest_pdf_rejects_wrong_extension(tmp_path: Path):
    pdf_path = tmp_path / "source.txt"
    pdf_path.write_text("Not a PDF.", encoding="utf-8")
    source = make_pdf_source(str(pdf_path))

    with pytest.raises(ValueError, match="Expected a .pdf file"):
        ingest_pdf(pdf_path, source)


def test_ingest_pdf_rejects_non_pdf_source(tmp_path: Path):
    pdf_path = tmp_path / "fixture.pdf"
    write_pdf_fixture(pdf_path)
    source = replace(make_pdf_source(str(pdf_path)), source_type="xml")

    with pytest.raises(ValueError, match="Expected a PDF source"):
        ingest_pdf(pdf_path, source)


def test_footnotes_that_start_high_on_a_short_page_are_split(tmp_path: Path):
    """Frazer page 293: one short body paragraph, then notes from 29% down."""
    pdf_path = tmp_path / "short_body.pdf"

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((54, 42), "THE LIBRARY", fontsize=9)
        page.insert_text(
            (54, 90), "And passing by Arabia he slew Emathion, son of", fontsize=9
        )
        page.insert_text(
            (54, 102), "Tithonus, and journeying through Libya he came.", fontsize=9
        )
        page.insert_text(
            (54, 240), "1 See Pindar, Olymp. iii. 11 sqq.; Pausanias, v. 7.", fontsize=7
        )
        page.insert_text(
            (54, 252), "2 Compare Diodorus Siculus, iv. 27. 1 sq.", fontsize=7
        )
        document.save(pdf_path)

    page = extract_pdf_pages(pdf_path).pages[0]

    assert "Emathion" in page.text and "Pindar" not in page.text
    assert page.footnotes.startswith("1 See Pindar")


def test_a_large_short_heading_does_not_set_the_body_size(tmp_path: Path):
    """Heumann's back matter: a big heading above normal-size paragraphs."""
    pdf_path = tmp_path / "heading.pdf"

    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((54, 90), "Study Questions for the Poem", fontsize=16)
        page.insert_text(
            (54, 130),
            "1. Who are the Muses? Why does the poet invoke them first?",
            fontsize=10,
        )
        page.insert_text(
            (54, 150),
            "2. Why do the Muses insult the poet before giving him a gift?",
            fontsize=10,
        )
        document.save(pdf_path)

    page = extract_pdf_pages(pdf_path).pages[0]

    assert "Who are the Muses" in page.text
    assert page.footnotes == ""
