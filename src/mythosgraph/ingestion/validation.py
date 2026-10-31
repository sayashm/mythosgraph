from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Mapping, cast

from mythosgraph.ingestion.schema import (
    SCHEMA_VERSION,
    Document,
    PassageRecord,
    load_source_manifest,
    validate_document,
    validate_passage_records,
)

CANONICAL_OUTPUT_FILES: dict[str, str] = {
    "hesiod_evelyn_white_1914": "data/processed/hesiod_evelyn_white_1914.json",
    "hesiod_theogony_perseus_xml": "data/processed/hesiod_theogony.json",
    "pseudo_apollodorus_library_frazer_1921_xml": (
        "data/processed/apollodorus_library.json"
    ),
    "pseudo_apollodorus_epitome_frazer_1921_xml": (
        "data/processed/apollodorus_epitome.json"
    ),
    "pseudo_apollodorus_library_frazer_1921_vol1_pdf": (
        "data/processed/pseudo_apollodorus_library_frazer_1921_vol1_pdf.json"
    ),
    "hesiod_theogony_heumann_2021_pdf": (
        "data/processed/hesiod_theogony_heumann_2021_pdf.json"
    ),
}


def sha256_file(file_path: Path) -> str:
    with file_path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def load_passage_output(output_path: Path) -> list[PassageRecord]:
    if not output_path.is_file():
        raise FileNotFoundError(f"Missing ingestion output: {output_path}")

    payload = json.loads(output_path.read_text(encoding="utf-8"))

    if not isinstance(payload, list):
        raise ValueError(f"Ingestion output must be a JSON list: {output_path}")
    if any(not isinstance(record, dict) for record in payload):
        raise ValueError(f"Every passage must be a JSON object: {output_path}")

    return cast(list[PassageRecord], payload)


def audit_ingestion_outputs(
    project_root: Path,
    *,
    output_files: Mapping[str, str] = CANONICAL_OUTPUT_FILES,
) -> dict[str, Any]:
    manifest_path = project_root / "data/sources.json"
    sources = load_source_manifest(manifest_path)
    configured_source_ids = set(output_files)
    manifest_source_ids = set(sources)

    if configured_source_ids != manifest_source_ids:
        missing = sorted(manifest_source_ids - configured_source_ids)
        unexpected = sorted(configured_source_ids - manifest_source_ids)
        raise ValueError(
            "Ingestion output mapping must cover every manifest source; "
            f"missing={missing}, unexpected={unexpected}"
        )

    source_reports: list[dict[str, Any]] = []
    global_passage_ids: set[str] = set()
    format_totals: dict[str, dict[str, int]] = {}
    total_passages = 0
    total_footnotes = 0
    total_page_passages = 0

    for source_id, source in sources.items():
        source_path = project_root / source.file_path

        if not source_path.is_file():
            raise FileNotFoundError(f"Missing source file: {source_path}")

        actual_source_hash = sha256_file(source_path)

        if actual_source_hash != source.sha256:
            raise ValueError(
                f"SHA-256 mismatch for {source_id}: "
                f"expected {source.sha256}, got {actual_source_hash}"
            )

        document = Document.from_source(source)
        validate_document(document, source)

        output_path = project_root / output_files[source_id]
        passages = load_passage_output(output_path)

        if not passages:
            raise ValueError(f"Ingestion output contains no passages: {output_path}")

        validate_passage_records(
            passages,
            expected_source_id=source_id,
            expected_document=document,
        )

        passage_ids = {cast(str, passage["passage_id"]) for passage in passages}
        duplicate_ids = passage_ids & global_passage_ids

        if duplicate_ids:
            duplicate = ", ".join(sorted(duplicate_ids))
            raise ValueError(f"Duplicate passage IDs across outputs: {duplicate}")

        global_passage_ids.update(passage_ids)
        footnote_passages = sum(
            passage["section"] == "footnotes" for passage in passages
        )
        page_passages = sum(passage["page"] is not None for passage in passages)
        output_hash = sha256_file(output_path)

        format_total = format_totals.setdefault(
            source.source_type,
            {"sources": 0, "passages": 0},
        )
        format_total["sources"] += 1
        format_total["passages"] += len(passages)
        total_passages += len(passages)
        total_footnotes += footnote_passages
        total_page_passages += page_passages

        source_reports.append(
            {
                "source_id": source_id,
                "source_type": source.source_type,
                "source_path": source.file_path,
                "source_sha256": actual_source_hash,
                "document": asdict(document),
                "output_path": output_files[source_id],
                "output_sha256": output_hash,
                "passage_count": len(passages),
                "footnote_passages": footnote_passages,
                "page_passages": page_passages,
                "empty_text_passages": 0,
                "duplicate_passage_ids": 0,
                "first_passage_id": passages[0]["passage_id"] if passages else None,
                "last_passage_id": passages[-1]["passage_id"] if passages else None,
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "manifest_path": "data/sources.json",
        "source_count": len(sources),
        "document_count": len(sources),
        "passage_count": total_passages,
        "footnote_passages": total_footnotes,
        "page_passages": total_page_passages,
        "empty_text_passages": 0,
        "duplicate_passage_ids": 0,
        "format_totals": {
            source_type: format_totals[source_type]
            for source_type in sorted(format_totals)
        },
        "sources": source_reports,
    }
