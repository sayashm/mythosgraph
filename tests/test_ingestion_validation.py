import hashlib
import json
from dataclasses import asdict, replace
from pathlib import Path

import pytest

from mythosgraph.ingestion.schema import (
    SCHEMA_VERSION,
    Document,
    Passage,
    Source,
    validate_document,
    validate_passage_records,
)
from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_source(file_path: str, sha256: str) -> Source:
    return Source(
        source_id="sample_source",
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
        sha256=sha256,
        license_status="test_only",
        redistribution_status="test_only",
    )


def write_audit_fixture(root: Path) -> tuple[Source, Path]:
    source_path = root / "data/raw/txt/sample.txt"
    source_path.parent.mkdir(parents=True)
    source_path.write_text("Sample source text.", encoding="utf-8")
    source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    source = make_source("data/raw/txt/sample.txt", source_hash)

    manifest_path = root / "data/sources.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "sources": [
                    {
                        "source_id": source.source_id,
                        "file_path": source.file_path,
                        "format": source.source_type,
                        "language": source.language,
                        "source_url": source.source_url,
                        "download_url": source.download_url,
                        "download_date": source.download_date,
                        "download_date_basis": source.download_date_basis,
                        "local_file_birth_time": source.local_file_birth_time,
                        "upstream_revision": source.upstream_revision,
                        "upstream_revision_type": source.upstream_revision_type,
                        "provenance_verified_at": source.provenance_verified_at,
                        "sha256": source.sha256,
                        "license_status": source.license_status,
                        "redistribution_status": source.redistribution_status,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    document = Document.from_source(source)
    passage = Passage.create(
        document,
        locator="sample:1",
        reference="Sample 1",
        section="1",
        text="Sample passage.",
    ).to_record()
    output_path = root / "data/processed/sample.json"
    output_path.parent.mkdir(parents=True)
    output_path.write_text(json.dumps([passage]), encoding="utf-8")

    return source, output_path


def test_validate_document_rejects_metadata_mismatch():
    source = make_source("data/raw/txt/sample.txt", "0" * 64)
    document = replace(Document.from_source(source), language="fa")

    with pytest.raises(ValueError, match="canonical source"):
        validate_document(document, source)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("source_type", "xml", "source_type does not match document"),
        ("language", "fa", "language does not match document"),
        ("reference", "", "reference must be a non-empty string"),
        ("page", 0, "page must be null or a positive integer"),
    ],
)
def test_validate_passages_reject_invalid_metadata(field, value, message):
    source = make_source("data/raw/txt/sample.txt", "0" * 64)
    document = Document.from_source(source)
    passage = Passage.create(
        document,
        locator="sample:1",
        reference="Sample 1",
        text="Sample text.",
    ).to_record()
    passage[field] = value

    with pytest.raises(ValueError, match=message):
        validate_passage_records([passage], expected_document=document)


def test_validate_passages_reject_unexpected_fields():
    source = make_source("data/raw/txt/sample.txt", "0" * 64)
    document = Document.from_source(source)
    passage = Passage.create(
        document,
        locator="sample:1",
        reference="Sample 1",
        text="Sample text.",
    ).to_record()
    passage["unexpected"] = "value"

    with pytest.raises(ValueError, match="unexpected fields"):
        validate_passage_records([passage], expected_document=document)


def test_audit_ingestion_outputs_validates_source_document_and_passages(
    tmp_path: Path,
):
    source, output_path = write_audit_fixture(tmp_path)

    report = audit_ingestion_outputs(
        tmp_path,
        output_files={source.source_id: "data/processed/sample.json"},
    )

    assert report["source_count"] == 1
    assert report["document_count"] == 1
    assert report["passage_count"] == 1
    assert report["empty_text_passages"] == 0
    assert report["duplicate_passage_ids"] == 0
    assert report["format_totals"] == {"txt": {"sources": 1, "passages": 1}}
    assert report["sources"][0]["document"] == asdict(Document.from_source(source))
    assert report["sources"][0]["output_path"] == str(output_path.relative_to(tmp_path))


def test_audit_ingestion_outputs_rejects_source_hash_mismatch(tmp_path: Path):
    source, _ = write_audit_fixture(tmp_path)
    source_path = tmp_path / source.file_path
    source_path.write_text("Tampered source text.", encoding="utf-8")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        audit_ingestion_outputs(
            tmp_path,
            output_files={source.source_id: "data/processed/sample.json"},
        )


def test_audit_ingestion_outputs_rejects_empty_output(tmp_path: Path):
    source, output_path = write_audit_fixture(tmp_path)
    output_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="contains no passages"):
        audit_ingestion_outputs(
            tmp_path,
            output_files={source.source_id: "data/processed/sample.json"},
        )


def test_load_passage_output_rejects_malformed_json(tmp_path: Path):
    output_path = tmp_path / "malformed.json"
    output_path.write_text("{", encoding="utf-8")

    with pytest.raises(json.JSONDecodeError):
        load_passage_output(output_path)


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"passages": []}, "must be a JSON list"),
        (["not-an-object"], "must be a JSON object"),
    ],
)
def test_load_passage_output_rejects_invalid_shape(
    tmp_path: Path,
    payload,
    message,
):
    output_path = tmp_path / "invalid-shape.json"
    output_path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match=message):
        load_passage_output(output_path)


@pytest.mark.skipif(
    not all((PROJECT_ROOT / path).exists() for path in CANONICAL_OUTPUT_FILES.values()),
    reason="Canonical ingestion outputs are not available locally.",
)
def test_audit_real_ingestion_outputs():
    report = audit_ingestion_outputs(PROJECT_ROOT)

    assert report["source_count"] == 6
    assert report["document_count"] == 6
    assert report["passage_count"] == 2756
    assert report["footnote_passages"] == 1557
    assert report["empty_text_passages"] == 0
    assert report["duplicate_passage_ids"] == 0
    assert report["format_totals"] == {
        "pdf": {"sources": 2, "passages": 942},
        "txt": {"sources": 1, "passages": 119},
        "xml": {"sources": 3, "passages": 1695},
    }
