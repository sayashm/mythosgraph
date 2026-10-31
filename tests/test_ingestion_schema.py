import json
import xml.etree.ElementTree as ET
from dataclasses import replace
from pathlib import Path

import pytest

from mythosgraph.ingestion.schema import (
    SCHEMA_VERSION,
    Source,
    load_source_manifest,
    validate_passage_records,
)
from mythosgraph.ingestion.tei_ingestor import (
    ingest_epitome,
    ingest_library,
    ingest_theogony,
)

TEI_NAMESPACE = "http://www.tei-c.org/ns/1.0"


def make_source(source_id: str) -> Source:
    return Source(
        source_id=source_id,
        file_path=f"data/raw/xml/{source_id}.xml",
        source_type="xml",
        language="en",
        source_url="https://example.com/source",
        download_url="https://example.com/source.xml",
        download_date="2026-10-29",
        download_date_basis="test_fixture",
        local_file_birth_time="2026-10-29T12:00:00+01:00",
        upstream_revision="test-revision",
        upstream_revision_type="test",
        provenance_verified_at="2026-10-31",
        sha256="0" * 64,
        license_status="test_only",
        redistribution_status="test_only",
    )


def write_xml(tmp_path: Path, body: str) -> Path:
    xml_path = tmp_path / "source.xml"
    xml_path.write_text(
        f'<TEI xmlns="{TEI_NAMESPACE}"><text><body>{body}</body></text></TEI>',
        encoding="utf-8",
    )
    return xml_path


def assert_common_passage_fields(passage: dict, source_id: str) -> None:
    assert passage["schema_version"] == SCHEMA_VERSION
    assert passage["passage_id"].startswith(f"{source_id}:")
    assert passage["document_id"] == f"document:{source_id}"
    assert passage["source_id"] == source_id
    assert passage["source_type"] == "xml"
    assert passage["language"] == "en"
    assert passage["page"] is None


def test_ingest_library_uses_canonical_source_id(tmp_path: Path):
    source = make_source("pseudo_apollodorus_library_frazer_1921_xml")
    xml_path = write_xml(
        tmp_path,
        """
        <div subtype="book" n="1">
          <div subtype="chapter" n="2">
            <div subtype="section" n="3">
              Zeus <note>Editorial note</note>ruled.
            </div>
          </div>
        </div>
        """,
    )

    passages = ingest_library(xml_path, source)

    assert len(passages) == 2
    passage, note = passages
    assert_common_passage_fields(passage, source.source_id)
    assert passage["passage_id"] == f"{source.source_id}:1.2.3"
    assert passage["reference"] == "Library 1.2.3"
    assert passage["section"] == "1.2.3"
    assert passage["text"] == "Zeus ruled."
    assert note["passage_id"] == f"{source.source_id}:1.2.3:note:1"
    assert note["reference"] == "Library 1.2.3 note 1"
    assert note["section"] == "footnotes"
    assert note["text"] == "Editorial note"


def test_ingest_epitome_uses_canonical_source_id(tmp_path: Path):
    source = make_source("pseudo_apollodorus_epitome_frazer_1921_xml")
    xml_path = write_xml(
        tmp_path,
        """
        <div subtype="chapter" n="4">
          <div subtype="section" n="5">
            Ariadne <note>First note</note>helped
            <note>Second note</note>Theseus.
          </div>
        </div>
        """,
    )

    passages = ingest_epitome(xml_path, source)

    assert len(passages) == 3
    passage, first_note, second_note = passages
    assert_common_passage_fields(passage, source.source_id)
    assert passage["passage_id"] == f"{source.source_id}:4.5"
    assert passage["reference"] == "Epitome 4.5"
    assert passage["section"] == "4.5"
    assert passage["text"] == "Ariadne helped Theseus."
    assert first_note["passage_id"] == f"{source.source_id}:4.5:note:1"
    assert first_note["text"] == "First note"
    assert second_note["passage_id"] == f"{source.source_id}:4.5:note:2"
    assert second_note["text"] == "Second note"


def test_ingest_theogony_preserves_string_marker(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")
    xml_path = write_xml(tmp_path, '<l n="929a">Heracles was born.</l>')

    passages = ingest_theogony(xml_path, source)

    assert len(passages) == 1
    passage = passages[0]
    assert_common_passage_fields(passage, source.source_id)
    assert passage["passage_id"] == f"{source.source_id}:929a"
    assert passage["reference"] == "Theogony line 929a"
    assert passage["section"] == "929a"


def test_ingest_theogony_rejects_malformed_xml(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")
    xml_path = tmp_path / "malformed.xml"
    xml_path.write_text("<TEI><text>", encoding="utf-8")

    with pytest.raises(ET.ParseError):
        ingest_theogony(xml_path, source)


def test_ingest_theogony_rejects_missing_file(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")

    with pytest.raises(FileNotFoundError):
        ingest_theogony(tmp_path / "missing.xml", source)


def test_ingest_theogony_stores_note_only_line_and_preserves_unicode(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")
    xml_path = write_xml(
        tmp_path,
        """
        <l n="1"><note>Editorial note only</note></l>
        <l n="2">Mnemosyne — Μνημοσύνη</l>
        """,
    )

    passages = ingest_theogony(xml_path, source)

    assert len(passages) == 2
    note, body = passages
    assert note["passage_id"].endswith(":1:note:1")
    assert note["section"] == "footnotes"
    assert note["text"] == "Editorial note only"
    assert body["passage_id"].endswith(":2")
    assert body["text"] == "Mnemosyne — Μνημοσύνη"


def test_ingest_theogony_rejects_duplicate_markers(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")
    xml_path = write_xml(
        tmp_path,
        '<l n="1">First.</l><l n="1">Second.</l>',
    )

    with pytest.raises(ValueError, match="Duplicate passage_id"):
        ingest_theogony(xml_path, source)


def test_ingest_theogony_rejects_non_xml_source(tmp_path: Path):
    source = replace(
        make_source("hesiod_theogony_perseus_xml"),
        source_type="txt",
    )
    xml_path = write_xml(tmp_path, '<l n="1">Sing of the gods.</l>')

    with pytest.raises(ValueError, match="Expected an XML source"):
        ingest_theogony(xml_path, source)


def test_load_source_manifest_reads_canonical_xml_sources():
    project_root = Path(__file__).resolve().parents[1]

    sources = load_source_manifest(project_root / "data/sources.json")

    assert {
        "hesiod_theogony_perseus_xml",
        "pseudo_apollodorus_epitome_frazer_1921_xml",
        "pseudo_apollodorus_library_frazer_1921_xml",
    }.issubset(sources)
    assert all(
        source.download_url.startswith("https://") for source in sources.values()
    )
    assert all(source.upstream_revision for source in sources.values())
    assert all(source.redistribution_status for source in sources.values())


def test_source_review_covers_every_manifest_source():
    project_root = Path(__file__).resolve().parents[1]
    sources = load_source_manifest(project_root / "data/sources.json")
    source_review = (project_root / "docs/source_review.md").read_text(encoding="utf-8")

    for source_id in sources:
        assert f"`{source_id}`" in source_review


def test_load_source_manifest_rejects_duplicate_ids(tmp_path: Path):
    manifest_path = tmp_path / "sources.json"
    source = {
        "source_id": "duplicate",
        "file_path": "data/raw/xml/source.xml",
        "format": "xml",
        "language": "en",
        "source_url": "https://example.com/source",
        "download_url": "https://example.com/source.xml",
        "download_date": "2026-10-29",
        "download_date_basis": "test_fixture",
        "local_file_birth_time": "2026-10-29T12:00:00+01:00",
        "upstream_revision": "test-revision",
        "upstream_revision_type": "test",
        "provenance_verified_at": "2026-10-31",
        "sha256": "0" * 64,
        "license_status": "test_only",
        "redistribution_status": "test_only",
    }
    manifest_path.write_text(
        json.dumps({"schema_version": SCHEMA_VERSION, "sources": [source, source]}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate source_id"):
        load_source_manifest(manifest_path)


def test_load_source_manifest_rejects_missing_provenance(tmp_path: Path):
    manifest_path = tmp_path / "sources.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "sources": [
                    {
                        "source_id": "missing-download-url",
                        "file_path": "data/raw/xml/source.xml",
                        "format": "xml",
                        "language": "en",
                        "sha256": "0" * 64,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="source_url"):
        load_source_manifest(manifest_path)


def test_validate_passage_records_rejects_duplicate_ids(tmp_path: Path):
    source = make_source("hesiod_theogony_perseus_xml")
    xml_path = write_xml(tmp_path, '<l n="1">Sing of the gods.</l>')
    passage = ingest_theogony(xml_path, source)[0]

    with pytest.raises(ValueError, match="Duplicate passage_id"):
        validate_passage_records([passage, passage])
