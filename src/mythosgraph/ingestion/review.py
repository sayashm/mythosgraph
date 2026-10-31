from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping, cast

from mythosgraph.ingestion.schema import (
    SCHEMA_VERSION,
    PassageRecord,
    load_source_manifest,
)
from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
)


def _sample_record(label: str, passage: PassageRecord) -> dict[str, Any]:
    text = cast(str, passage["text"])
    return {
        "label": label,
        "passage_id": passage["passage_id"],
        "reference": passage["reference"],
        "section": passage["section"],
        "page": passage["page"],
        "text_characters": len(text),
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "text_preview": text[:240],
    }


def select_review_samples(passages: list[PassageRecord]) -> list[dict[str, Any]]:
    body_passages = [
        passage for passage in passages if passage["section"] != "footnotes"
    ]

    if not body_passages:
        raise ValueError("Cannot review an output without body passages")

    samples = [
        _sample_record("first", body_passages[0]),
        _sample_record("middle", body_passages[len(body_passages) // 2]),
        _sample_record("last", body_passages[-1]),
    ]
    footnote = next(
        (passage for passage in passages if passage["section"] == "footnotes"),
        None,
    )

    if footnote is not None:
        samples.append(_sample_record("first_footnote", footnote))

    return samples


def build_ingestion_sample_review(
    project_root: Path,
    *,
    output_files: Mapping[str, str] = CANONICAL_OUTPUT_FILES,
) -> dict[str, Any]:
    audit_ingestion_outputs(project_root, output_files=output_files)
    sources = load_source_manifest(project_root / "data/sources.json")
    source_reviews: list[dict[str, Any]] = []

    for source_id, source in sources.items():
        passages = load_passage_output(project_root / output_files[source_id])
        samples = select_review_samples(passages)
        source_reviews.append(
            {
                "source_id": source_id,
                "source_type": source.source_type,
                "output_path": output_files[source_id],
                "passage_count": len(passages),
                "sample_count": len(samples),
                "samples": samples,
            }
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "source_count": len(source_reviews),
        "review_policy": "first, middle, last body passage; first footnote when present",
        "sources": source_reviews,
    }
