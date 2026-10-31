from dataclasses import replace
from pathlib import Path

import pytest

from mythosgraph.ingestion.schema import Source, load_source_manifest
from mythosgraph.ingestion.txt_ingestor import ingest_theogony_txt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TXT_PATH = PROJECT_ROOT / "data/raw/txt/hesiod_collected_works_evelyn_white.txt"


def make_txt_source(file_path: str) -> Source:
    return Source(
        source_id="test_txt_source",
        file_path=file_path,
        source_type="txt",
        language="en",
        source_url="https://example.com/source",
        download_url="https://example.com/source.txt",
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


def fixture_text(*, duplicate_range: bool = False) -> str:
    second_range = "1-2" if duplicate_range else "3-4"
    return f"""PREFACE

THE THEOGONY

(ll. 1-2) First café passage with note 1601.

(ll {second_range}) Second passage with note 1602.

THE CATALOGUES OF WOMEN AND EOIAE1701

This neighbouring work must not be extracted.

ENDNOTES

1601 (return) [ First note with Unicode: naïve.]

1602 (return) [ Second note.]

1701 (return) [ Note from the next work.]
"""


def write_fixture(path: Path, *, duplicate_range: bool = False) -> None:
    path.write_text(
        fixture_text(duplicate_range=duplicate_range),
        encoding="utf-8",
    )


def test_ingest_theogony_txt_extracts_target_work_and_endnotes(tmp_path: Path):
    txt_path = tmp_path / "fixture.txt"
    write_fixture(txt_path)
    source = make_txt_source(str(txt_path))

    result = ingest_theogony_txt(txt_path, source)

    assert result.target_work == "Theogony"
    assert result.body_passages == 2
    assert result.footnote_passages == 2
    assert result.referenced_note_ids == ["1601", "1602"]
    assert [passage["passage_id"] for passage in result.passages] == [
        "test_txt_source:theogony:1-2",
        "test_txt_source:theogony:3-4",
        "test_txt_source:theogony:note:1601",
        "test_txt_source:theogony:note:1602",
    ]

    first_body, second_body, first_note, second_note = result.passages

    assert first_body["reference"] == "Theogony lines 1-2"
    assert first_body["section"] == "1-2"
    assert first_body["page"] is None
    assert first_body["text"] == "First café passage with note 1601."
    assert second_body["text"] == "Second passage with note 1602."
    assert first_note["section"] == "footnotes"
    assert first_note["text"] == "First note with Unicode: naïve."
    assert second_note["text"] == "Second note."
    assert all(
        "neighbouring work" not in passage["text"] for passage in result.passages
    )


def test_ingest_theogony_txt_rejects_duplicate_ranges(tmp_path: Path):
    txt_path = tmp_path / "duplicate.txt"
    write_fixture(txt_path, duplicate_range=True)
    source = make_txt_source(str(txt_path))

    with pytest.raises(ValueError, match="Duplicate passage_id"):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_invalid_utf8(tmp_path: Path):
    txt_path = tmp_path / "invalid.txt"
    txt_path.write_bytes(b"THE THEOGONY\n\xff\xfe")
    source = make_txt_source(str(txt_path))

    with pytest.raises(UnicodeDecodeError):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_missing_file(tmp_path: Path):
    txt_path = tmp_path / "missing.txt"
    source = make_txt_source(str(txt_path))

    with pytest.raises(FileNotFoundError):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_wrong_extension(tmp_path: Path):
    txt_path = tmp_path / "source.md"
    txt_path.write_text(fixture_text(), encoding="utf-8")
    source = make_txt_source(str(txt_path))

    with pytest.raises(ValueError, match="Expected a .txt file"):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_missing_work_heading(tmp_path: Path):
    txt_path = tmp_path / "missing.txt"
    txt_path.write_text("ENDNOTES\n", encoding="utf-8")
    source = make_txt_source(str(txt_path))

    with pytest.raises(ValueError, match="Theogony heading"):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_empty_line_range(tmp_path: Path):
    txt_path = tmp_path / "empty.txt"
    txt_path.write_text(
        """THE THEOGONY

(ll. 1-2)

THE CATALOGUES OF WOMEN AND EOIAE1701

ENDNOTES
""",
        encoding="utf-8",
    )
    source = make_txt_source(str(txt_path))

    with pytest.raises(ValueError, match="contain no text"):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_missing_endnote(tmp_path: Path):
    txt_path = tmp_path / "missing-note.txt"
    txt_path.write_text(
        fixture_text().replace("1602 (return) [ Second note.]\n", ""),
        encoding="utf-8",
    )
    source = make_txt_source(str(txt_path))

    with pytest.raises(ValueError, match="Missing Theogony endnotes: 1602"):
        ingest_theogony_txt(txt_path, source)


def test_ingest_theogony_txt_rejects_non_txt_source(tmp_path: Path):
    txt_path = tmp_path / "fixture.txt"
    write_fixture(txt_path)
    source = replace(make_txt_source(str(txt_path)), source_type="xml")

    with pytest.raises(ValueError, match="Expected a TXT source"):
        ingest_theogony_txt(txt_path, source)


@pytest.mark.skipif(
    not TXT_PATH.exists(),
    reason="The source TXT is not available locally.",
)
def test_ingest_real_evelyn_white_theogony():
    sources = load_source_manifest(PROJECT_ROOT / "data/sources.json")
    source = sources["hesiod_evelyn_white_1914"]

    result = ingest_theogony_txt(TXT_PATH, source)

    assert result.target_work == "Theogony"
    assert result.body_passages == 88
    assert result.footnote_passages == 31
    assert len(result.passages) == 119
    assert result.referenced_note_ids == [str(note_id) for note_id in range(1601, 1632)]
    assert result.passages[0]["passage_id"].endswith("theogony:1-25")
    assert result.passages[87]["passage_id"].endswith("theogony:1021-1022")
    assert result.passages[-1]["passage_id"].endswith("theogony:note:1631")
