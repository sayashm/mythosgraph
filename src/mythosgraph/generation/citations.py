from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from mythosgraph.ingestion.schema import PassageRecord
from mythosgraph.ingestion.validation import load_passage_output
from mythosgraph.processing.chunk_pipeline import chunking_input_paths
from mythosgraph.processing.chunking import SPAN_SEPARATOR, ChunkRecord

SOURCE_MANIFEST_PATH = "data/sources.json"
SOURCE_FIELDS = (
    "source_id",
    "title",
    "author",
    "translator",
    "year",
    "format",
    "source_url",
    "license_status",
)


def load_sources(project_root: Path) -> dict[str, dict[str, Any]]:
    """Citation metadata per source, from the source manifest."""
    manifest = json.loads(
        (project_root / SOURCE_MANIFEST_PATH).read_text(encoding="utf-8")
    )
    return {
        source["source_id"]: {field: source.get(field) for field in SOURCE_FIELDS}
        for source in manifest["sources"]
    }


def load_passages(
    project_root: Path, source_ids: Iterable[str]
) -> dict[str, PassageRecord]:
    """Passages by ID for the given sources, from the inputs that were chunked.

    The PDFs are chunked from their cleaned view, so citations resolve there.
    """
    paths = chunking_input_paths(project_root)
    return {
        passage["passage_id"]: passage
        for source_id in sorted(set(source_ids))
        for passage in load_passage_output(paths[source_id])
    }


def reference_range(references: list[str]) -> str:
    """'Library 1.7.1' or 'Theogony line 520 - Theogony line 530'."""
    unique = list(dict.fromkeys(references))
    if len(unique) <= 2:
        return "; ".join(unique)
    return f"{unique[0]} - {unique[-1]}"


def display_citation(source: Mapping[str, Any], references: list[str]) -> str:
    """Human-readable form, e.g. 'Pseudo-Apollodorus, Library (tr. Sir James
    George Frazer, 1921, xml), Library 2.5.1'."""
    translator = f"tr. {source['translator']}, " if source.get("translator") else ""
    return (
        f"{source['author']}, {source['title']} "
        f"({translator}{source['year']}, {source['format']}), "
        f"{reference_range(references)}"
    )


def build_citation(
    label: str,
    chunk: ChunkRecord,
    passages: Mapping[str, PassageRecord],
    sources: Mapping[str, Mapping[str, Any]],
    shown_text_sha256: str | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """A full citation for one chunk, and any problems found while checking it.

    Each span is resolved to its ingestion passage; the quoted slices must
    rebuild the chunk text, and that text must be the one shown to the model.
    """
    errors: list[str] = []
    cited_passages = []
    quotes = []

    for span in chunk["spans"]:
        passage = passages.get(span["passage_id"])

        if passage is None:
            errors.append(f"{label}: unknown passage {span['passage_id']}")
            continue
        if passage["source_id"] != chunk["source_id"]:
            errors.append(
                f"{label}: passage {span['passage_id']} is from another source"
            )

        quote = str(passage["text"])[span["start"] : span["end"]]
        quotes.append(quote)
        cited_passages.append(
            {
                "passage_id": passage["passage_id"],
                "reference": passage["reference"],
                "section": passage["section"],
                "page": passage["page"],
                "start": span["start"],
                "end": span["end"],
                "quote": quote,
            }
        )

    rebuilt = SPAN_SEPARATOR.join(quotes)
    rebuilt_sha256 = hashlib.sha256(rebuilt.encode("utf-8")).hexdigest()

    if not errors and rebuilt_sha256 != chunk["text_sha256"]:
        errors.append(f"{label}: passages do not rebuild the chunk text")
    if shown_text_sha256 is not None and shown_text_sha256 != chunk["text_sha256"]:
        errors.append(f"{label}: chunk text changed since it was shown to the model")

    source = sources.get(chunk["source_id"])

    if source is None:
        errors.append(f"{label}: source {chunk['source_id']} is not in the manifest")
        source = {"source_id": chunk["source_id"]}

    citation = {
        "label": label,
        "chunk_id": chunk["chunk_id"],
        "content_kind": chunk["content_kind"],
        "source": dict(source),
        "references": chunk["references"],
        "pages": chunk["pages"],
        "passages": cited_passages,
        "display": display_citation(source, chunk["references"])
        if "author" in source
        else chunk["chunk_id"],
    }
    return citation, errors


def add_citations(
    record: dict[str, Any],
    chunks_by_id: Mapping[str, ChunkRecord],
    passages: Mapping[str, PassageRecord],
    sources: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """Attach full citations for the chunks an answer used; fold in errors."""
    shown = {entry["label"]: entry for entry in record["context"]}
    citations = []
    errors = []

    # Show citations in label order (C1, C2, ...), not the model's order.
    for used in sorted(record["used_chunks"], key=lambda used: int(used["label"][1:])):
        chunk = chunks_by_id.get(used["chunk_id"])

        if chunk is None:
            errors.append(
                f"{used['label']}: chunk {used['chunk_id']} is not in the corpus"
            )
            continue

        citation, problems = build_citation(
            used["label"],
            chunk,
            passages,
            sources,
            shown[used["label"]].get("text_sha256"),
        )
        citations.append(citation)
        errors.extend(problems)

    record["citations"] = citations
    record["validation_errors"] = [*record["validation_errors"], *errors]
    record["valid"] = not record["validation_errors"]
    return record
