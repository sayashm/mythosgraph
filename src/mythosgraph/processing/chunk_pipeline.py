from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, cast

from mythosgraph.ingestion.schema import PassageRecord
from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
    sha256_file,
)
from mythosgraph.processing.chunk_quality import (
    TINY_CHUNK_WORDS,
    chunk_quality,
    passage_baseline,
    select_chunk_samples,
)
from mythosgraph.processing.chunking import (
    CHUNK_SCHEMA_VERSION,
    SECTION_AWARE,
    ChunkingConfig,
    ChunkRecord,
    chunk_passages,
    validate_chunks,
)
from mythosgraph.processing.pdf_cleaner import FRAZER_SOURCE_ID, HEUMANN_SOURCE_ID

CLEANED_PDF_SOURCE_IDS = (HEUMANN_SOURCE_ID, FRAZER_SOURCE_ID)
CORPUS_STRATEGY = SECTION_AWARE
CORPUS_DIRECTORY = "data/chunks/corpus"
MANIFEST_PATH = "data/chunks/chunk_manifest.json"
PDF_CLEANING_REPORT_PATH = "data/processed/pdf_cleaning_report.json"


def write_json(file_path: Path, value: object) -> None:
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def chunking_input_paths(project_root: Path) -> dict[str, Path]:
    """Use the cleaned view for PDFs and the canonical output for the rest."""
    cleaning_report = json.loads(
        (project_root / PDF_CLEANING_REPORT_PATH).read_text(encoding="utf-8")
    )
    cleaned_hashes = {
        source["source_id"]: source["output_sha256"]
        for source in cleaning_report["sources"]
    }
    inputs: dict[str, Path] = {}

    for source_id, output_path in CANONICAL_OUTPUT_FILES.items():
        if source_id not in CLEANED_PDF_SOURCE_IDS:
            inputs[source_id] = project_root / output_path
            continue

        cleaned_path = project_root / f"data/processed/cleaned/{source_id}.json"

        if sha256_file(cleaned_path) != cleaned_hashes[source_id]:
            raise ValueError(
                f"Cleaned PDF output is stale for {source_id}; "
                "run scripts/clean_pdf.py first"
            )

        inputs[source_id] = cleaned_path

    return inputs


def load_chunking_inputs(
    project_root: Path,
) -> tuple[dict[str, Path], dict[str, list[PassageRecord]]]:
    """Audit the ingestion chain, then load the passages that get chunked."""
    audit_ingestion_outputs(project_root)
    paths = chunking_input_paths(project_root)
    return paths, {
        source_id: load_passage_output(path) for source_id, path in paths.items()
    }


def build_chunk_corpus(
    project_root: Path, config: ChunkingConfig | None = None
) -> dict[str, Any]:
    """Write the official section-aware chunks and their manifest."""
    config = config or ChunkingConfig()
    paths, passages_by_source = load_chunking_inputs(project_root)
    outputs: list[dict[str, Any]] = []

    for source_id, passages in passages_by_source.items():
        chunks = chunk_passages(passages, CORPUS_STRATEGY, config)
        output_path = project_root / CORPUS_DIRECTORY / f"{source_id}.json"
        write_json(output_path, chunks)
        outputs.append(
            {
                "source_id": source_id,
                "path": str(output_path.relative_to(project_root)),
                "sha256": sha256_file(output_path),
                "chunks": len(chunks),
                "content_kind_counts": dict(
                    sorted(Counter(chunk["content_kind"] for chunk in chunks).items())
                ),
            }
        )

    manifest = {
        "chunk_schema_version": CHUNK_SCHEMA_VERSION,
        "strategy": CORPUS_STRATEGY,
        "config": config.to_record(),
        "inputs": [
            {
                "source_id": source_id,
                "path": str(path.relative_to(project_root)),
                "sha256": sha256_file(path),
                "passages": len(passages_by_source[source_id]),
            }
            for source_id, path in paths.items()
        ],
        "outputs": outputs,
        "chunk_count": sum(output["chunks"] for output in outputs),
    }
    write_json(project_root / MANIFEST_PATH, manifest)
    return manifest


def _load_chunks(file_path: Path) -> list[ChunkRecord]:
    if not file_path.is_file():
        raise FileNotFoundError(f"Missing chunk output: {file_path}")

    payload = json.loads(file_path.read_text(encoding="utf-8"))

    if not isinstance(payload, list) or any(
        not isinstance(chunk, dict) for chunk in payload
    ):
        raise ValueError(f"Chunk output must be a JSON list of objects: {file_path}")

    return cast(list[ChunkRecord], payload)


def load_corpus_chunks(project_root: Path) -> list[ChunkRecord]:
    """Load the official chunks in manifest order; run the audit first."""
    manifest = json.loads((project_root / MANIFEST_PATH).read_text(encoding="utf-8"))
    return [
        chunk
        for output in manifest["outputs"]
        for chunk in _load_chunks(project_root / output["path"])
    ]


def audit_chunk_corpus(project_root: Path) -> dict[str, Any]:
    """Re-check the official chunks against their inputs and quality gates."""
    manifest_path = project_root / MANIFEST_PATH

    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing chunk manifest: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    if manifest.get("chunk_schema_version") != CHUNK_SCHEMA_VERSION:
        raise ValueError(f"Chunk manifest schema must be {CHUNK_SCHEMA_VERSION}")
    if manifest.get("strategy") != CORPUS_STRATEGY:
        raise ValueError(f"Chunk corpus strategy must be {CORPUS_STRATEGY}")

    config = ChunkingConfig(**manifest["config"])
    paths, passages_by_source = load_chunking_inputs(project_root)
    inputs = {record["source_id"]: record for record in manifest["inputs"]}
    outputs = {record["source_id"]: record for record in manifest["outputs"]}

    if set(inputs) != set(paths) or set(outputs) != set(paths):
        raise ValueError("Chunk manifest must cover every canonical source")

    chunk_ids: set[str] = set()
    all_chunks: list[ChunkRecord] = []
    all_passages: list[PassageRecord] = []
    source_reports: list[dict[str, Any]] = []
    failures: list[str] = []

    for source_id, passages in passages_by_source.items():
        if sha256_file(paths[source_id]) != inputs[source_id]["sha256"]:
            raise ValueError(
                f"Chunk input changed for {source_id}; run scripts/build_chunks.py"
            )

        output_path = project_root / outputs[source_id]["path"]

        if sha256_file(output_path) != outputs[source_id]["sha256"]:
            raise ValueError(f"Chunk output hash mismatch for {source_id}")

        chunks = _load_chunks(output_path)

        if any(
            chunk.get("chunk_schema_version") != CHUNK_SCHEMA_VERSION
            for chunk in chunks
        ):
            raise ValueError(f"Unsupported chunk schema in {source_id}")
        if any(chunk.get("strategy") != CORPUS_STRATEGY for chunk in chunks):
            raise ValueError(f"Unexpected chunk strategy in {source_id}")

        validate_chunks(chunks, passages, config)

        for chunk in chunks:
            if chunk["chunk_id"] in chunk_ids:
                raise ValueError(
                    f"Duplicate chunk_id across sources: {chunk['chunk_id']}"
                )
            chunk_ids.add(chunk["chunk_id"])

        metrics = chunk_quality(chunks, passages)
        gates = {
            "mixed_note_body_chunks": metrics["mixed_note_body_chunks"] == 0,
            "cross_group_chunks": metrics["cross_group_chunks"] == 0,
            "duplicate_chunks": metrics["duplicate_chunks"] == 0,
            "redundancy": metrics["redundancy"] == 1.0,
        }
        failures.extend(
            f"{source_id}: {gate}" for gate, passed in gates.items() if not passed
        )
        source_reports.append(
            {
                "source_id": source_id,
                "chunk_path": outputs[source_id]["path"],
                "chunk_sha256": outputs[source_id]["sha256"],
                "passage_baseline": passage_baseline(passages),
                "metrics": metrics,
                "gates": gates,
                "samples": select_chunk_samples(chunks, passages),
            }
        )
        all_chunks.extend(chunks)
        all_passages.extend(passages)

    if failures:
        raise ValueError(f"Chunk quality gates failed: {', '.join(failures)}")

    return {
        "chunk_schema_version": CHUNK_SCHEMA_VERSION,
        "strategy": CORPUS_STRATEGY,
        "config": config.to_record(),
        "tiny_chunk_words": TINY_CHUNK_WORDS,
        "manifest_sha256": sha256_file(manifest_path),
        "source_count": len(source_reports),
        "chunk_count": len(all_chunks),
        "passage_baseline": passage_baseline(all_passages),
        "totals": chunk_quality(all_chunks, all_passages),
        "sources": source_reports,
    }
