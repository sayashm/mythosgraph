import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

SCHEMA_VERSION = "1.0"

PassageValue = str | int | None
PassageRecord = dict[str, PassageValue]


def _required_string(record: dict[str, Any], field: str) -> str:
    value = record.get(field)

    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Manifest field {field!r} must be a non-empty string")

    return value


def _required_https_url(record: dict[str, Any], field: str) -> str:
    value = _required_string(record, field)

    if not value.startswith("https://"):
        raise ValueError(f"Manifest field {field!r} must use HTTPS")

    return value


def _required_iso_date(record: dict[str, Any], field: str) -> str:
    value = _required_string(record, field)

    try:
        date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"Manifest field {field!r} must be an ISO date") from error

    return value


def _required_iso_datetime(record: dict[str, Any], field: str) -> str:
    value = _required_string(record, field)

    try:
        datetime.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"Manifest field {field!r} must be an ISO datetime") from error

    return value


@dataclass(frozen=True, slots=True)
class Source:
    source_id: str
    file_path: str
    source_type: str
    language: str
    source_url: str
    download_url: str
    download_date: str
    download_date_basis: str
    local_file_birth_time: str
    upstream_revision: str
    upstream_revision_type: str
    provenance_verified_at: str
    sha256: str
    license_status: str
    redistribution_status: str

    @classmethod
    def from_manifest_record(cls, record: dict[str, Any]) -> "Source":
        sha256 = _required_string(record, "sha256")

        if len(sha256) != 64 or any(
            character not in "0123456789abcdef" for character in sha256
        ):
            raise ValueError(
                "Manifest field 'sha256' must be a lowercase SHA-256 digest"
            )

        return cls(
            source_id=_required_string(record, "source_id"),
            file_path=_required_string(record, "file_path"),
            source_type=_required_string(record, "format"),
            language=_required_string(record, "language"),
            source_url=_required_https_url(record, "source_url"),
            download_url=_required_https_url(record, "download_url"),
            download_date=_required_iso_date(record, "download_date"),
            download_date_basis=_required_string(record, "download_date_basis"),
            local_file_birth_time=_required_iso_datetime(
                record, "local_file_birth_time"
            ),
            upstream_revision=_required_string(record, "upstream_revision"),
            upstream_revision_type=_required_string(record, "upstream_revision_type"),
            provenance_verified_at=_required_iso_date(record, "provenance_verified_at"),
            sha256=sha256,
            license_status=_required_string(record, "license_status"),
            redistribution_status=_required_string(record, "redistribution_status"),
        )


@dataclass(frozen=True, slots=True)
class Document:
    schema_version: str
    document_id: str
    source_id: str
    source_type: str
    language: str
    content_hash: str

    @classmethod
    def from_source(cls, source: Source) -> "Document":
        return cls(
            schema_version=SCHEMA_VERSION,
            document_id=f"document:{source.source_id}",
            source_id=source.source_id,
            source_type=source.source_type,
            language=source.language,
            content_hash=source.sha256,
        )


@dataclass(frozen=True, slots=True)
class Passage:
    schema_version: str
    passage_id: str
    document_id: str
    source_id: str
    source_type: str
    language: str
    reference: str
    section: str | None
    page: int | None
    text: str

    @classmethod
    def create(
        cls,
        document: Document,
        locator: str,
        reference: str,
        text: str,
        *,
        page: int | None = None,
        section: str | None = None,
    ) -> "Passage":
        if not locator.strip():
            raise ValueError("Passage locator must be a non-empty string")
        if not reference.strip():
            raise ValueError("Passage reference must be a non-empty string")
        if not text.strip():
            raise ValueError("Passage text must be a non-empty string")
        if page is not None and page < 1:
            raise ValueError("Passage page must be a positive integer")

        return cls(
            schema_version=document.schema_version,
            passage_id=f"{document.source_id}:{locator}",
            document_id=document.document_id,
            source_id=document.source_id,
            source_type=document.source_type,
            language=document.language,
            reference=reference,
            section=section,
            page=page,
            text=text,
        )

    def to_record(self) -> PassageRecord:
        return asdict(self)


def load_source_manifest(manifest_path: Path) -> dict[str, Source]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"Source manifest schema must be {SCHEMA_VERSION}")

    records = manifest.get("sources")

    if not isinstance(records, list):
        raise ValueError("Source manifest must contain a 'sources' list")

    sources: dict[str, Source] = {}

    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each source manifest entry must be an object")

        source = Source.from_manifest_record(record)

        if source.source_id in sources:
            raise ValueError(f"Duplicate source_id in manifest: {source.source_id}")

        sources[source.source_id] = source

    return sources


def validate_passage_records(
    passages: list[PassageRecord],
    *,
    expected_source_id: str | None = None,
    expected_document: Document | None = None,
) -> None:
    required_fields = set(Passage.__dataclass_fields__)
    passage_ids: set[str] = set()

    if expected_document is not None:
        if (
            expected_source_id is not None
            and expected_source_id != expected_document.source_id
        ):
            raise ValueError("Expected source_id does not match expected document")
        expected_source_id = expected_document.source_id

    for passage in passages:
        if not isinstance(passage, dict):
            raise ValueError("Each passage must be an object")

        missing_fields = required_fields - passage.keys()

        if missing_fields:
            missing = ", ".join(sorted(missing_fields))
            raise ValueError(f"Passage is missing required fields: {missing}")

        extra_fields = passage.keys() - required_fields

        if extra_fields:
            extra = ", ".join(sorted(extra_fields))
            raise ValueError(f"Passage contains unexpected fields: {extra}")

        passage_id = passage["passage_id"]
        source_id = passage["source_id"]
        document_id = passage["document_id"]
        source_type = passage["source_type"]
        language = passage["language"]
        reference = passage["reference"]
        section = passage["section"]
        page = passage["page"]
        text = passage["text"]

        if passage["schema_version"] != SCHEMA_VERSION:
            raise ValueError(f"Unsupported passage schema: {passage['schema_version']}")
        if not isinstance(source_id, str) or not source_id.strip():
            raise ValueError("Passage source_id must be a non-empty string")
        if not isinstance(passage_id, str) or not passage_id.strip():
            raise ValueError("Passage passage_id must be a non-empty string")
        if not passage_id.startswith(f"{source_id}:"):
            raise ValueError("passage_id must start with the canonical source_id")
        if passage_id in passage_ids:
            raise ValueError(f"Duplicate passage_id: {passage_id}")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Passage document_id must be a non-empty string")
        if document_id != f"document:{source_id}":
            raise ValueError("document_id must be derived from the canonical source_id")
        if expected_source_id is not None and source_id != expected_source_id:
            raise ValueError(f"Unexpected source_id: {source_id}")
        if not isinstance(source_type, str) or not source_type.strip():
            raise ValueError("Passage source_type must be a non-empty string")
        if not isinstance(language, str) or not language.strip():
            raise ValueError("Passage language must be a non-empty string")
        if not isinstance(reference, str) or not reference.strip():
            raise ValueError("Passage reference must be a non-empty string")
        if section is not None and (
            not isinstance(section, str) or not section.strip()
        ):
            raise ValueError("Passage section must be null or a non-empty string")
        if page is not None and (
            not isinstance(page, int) or isinstance(page, bool) or page < 1
        ):
            raise ValueError("Passage page must be null or a positive integer")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Passage text must be a non-empty string")

        if expected_document is not None:
            if passage["schema_version"] != expected_document.schema_version:
                raise ValueError("Passage schema_version does not match document")
            if document_id != expected_document.document_id:
                raise ValueError("Passage document_id does not match document")
            if source_type != expected_document.source_type:
                raise ValueError("Passage source_type does not match document")
            if language != expected_document.language:
                raise ValueError("Passage language does not match document")

        passage_ids.add(passage_id)


def validate_document(document: Document, source: Source) -> None:
    expected_document = Document.from_source(source)

    if document != expected_document:
        raise ValueError(
            f"Document does not match canonical source {source.source_id!r}"
        )
