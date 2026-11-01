import hashlib
from pathlib import Path

import pytest

from mythosgraph.generation.citations import (
    add_citations,
    build_citation,
    display_citation,
    load_sources,
    reference_range,
)
from mythosgraph.processing.chunking import SPAN_SEPARATOR

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE = {
    "source_id": "lib",
    "title": "Library",
    "author": "Pseudo-Apollodorus",
    "translator": "Sir James George Frazer",
    "year": 1921,
    "format": "xml",
}
PASSAGES = {
    "lib:2.5.1": {
        "passage_id": "lib:2.5.1",
        "source_id": "lib",
        "reference": "Library 2.5.1",
        "section": "2.5.1",
        "page": None,
        "text": "First, Eurystheus ordered him to bring the skin of the Nemean lion.",
    },
    "lib:2.5.2": {
        "passage_id": "lib:2.5.2",
        "source_id": "lib",
        "reference": "Library 2.5.2",
        "section": "2.5.2",
        "page": None,
        "text": "As a second labour he ordered him to kill the Lernaean hydra.",
    },
}


def make_chunk(spans: list[tuple[str, int, int]]) -> dict:
    text = SPAN_SEPARATOR.join(
        PASSAGES[passage_id]["text"][start:end] for passage_id, start, end in spans
    )
    return {
        "chunk_id": "lib:2.5.1:chunk",
        "source_id": "lib",
        "content_kind": "body",
        "references": [PASSAGES[passage_id]["reference"] for passage_id, _, _ in spans],
        "pages": [],
        "spans": [
            {"passage_id": passage_id, "start": start, "end": end}
            for passage_id, start, end in spans
        ],
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


CHUNK = make_chunk([("lib:2.5.1", 7, 67), ("lib:2.5.2", 0, 61)])


def test_reference_range_and_display():
    assert reference_range(["Library 2.5.1"]) == "Library 2.5.1"
    assert reference_range(["A", "A", "B"]) == "A; B"
    assert reference_range(["line 1", "line 5", "line 10"]) == "line 1 - line 10"
    assert display_citation(SOURCE, ["Library 2.5.1"]) == (
        "Pseudo-Apollodorus, Library (tr. Sir James George Frazer, 1921, xml), "
        "Library 2.5.1"
    )


def test_citation_resolves_spans_to_passages_and_quotes():
    citation, errors = build_citation(
        "C1", CHUNK, PASSAGES, {"lib": SOURCE}, CHUNK["text_sha256"]
    )

    assert errors == []
    assert citation["label"] == "C1"
    assert citation["source"]["translator"] == "Sir James George Frazer"
    assert [passage["passage_id"] for passage in citation["passages"]] == [
        "lib:2.5.1",
        "lib:2.5.2",
    ]
    assert citation["passages"][0]["quote"].startswith("Eurystheus ordered him")
    assert citation["passages"][0]["start"] == 7
    assert citation["display"].endswith("Library 2.5.1; Library 2.5.2")


def test_citation_reports_unknown_passages_and_changed_text():
    unknown = dict(CHUNK, spans=[{"passage_id": "lib:9.9.9", "start": 0, "end": 5}])
    _, errors = build_citation("C2", unknown, PASSAGES, {"lib": SOURCE})
    assert errors == ["C2: unknown passage lib:9.9.9"]

    shifted = dict(CHUNK, spans=[dict(CHUNK["spans"][0], start=8), CHUNK["spans"][1]])
    _, errors = build_citation("C1", shifted, PASSAGES, {"lib": SOURCE})
    assert errors == ["C1: passages do not rebuild the chunk text"]

    _, errors = build_citation("C1", CHUNK, PASSAGES, {"lib": SOURCE}, "old-hash")
    assert errors == ["C1: chunk text changed since it was shown to the model"]

    _, errors = build_citation("C1", CHUNK, PASSAGES, {})
    assert errors == ["C1: source lib is not in the manifest"]


def test_citation_rejects_a_passage_from_another_source():
    passages = dict(PASSAGES)
    passages["lib:2.5.2"] = dict(PASSAGES["lib:2.5.2"], source_id="other")
    _, errors = build_citation("C1", CHUNK, passages, {"lib": SOURCE})

    assert errors == ["C1: passage lib:2.5.2 is from another source"]


def test_add_citations_covers_used_chunks_and_updates_validity():
    record = {
        "context": [{"label": "C1", "text_sha256": CHUNK["text_sha256"]}],
        "used_chunks": [{"label": "C1", "chunk_id": CHUNK["chunk_id"]}],
        "validation_errors": [],
        "valid": True,
    }
    add_citations(record, {CHUNK["chunk_id"]: CHUNK}, PASSAGES, {"lib": SOURCE})

    assert record["valid"] is True
    assert [citation["chunk_id"] for citation in record["citations"]] == [
        CHUNK["chunk_id"]
    ]

    record["context"][0]["text_sha256"] = "old-hash"
    add_citations(record, {CHUNK["chunk_id"]: CHUNK}, PASSAGES, {"lib": SOURCE})
    assert record["valid"] is False
    assert "changed since it was shown" in record["validation_errors"][0]


def test_add_citations_lists_citations_in_label_order():
    other = dict(CHUNK, chunk_id="lib:2.5.2:chunk")
    record = {
        "context": [{"label": "C1"}, {"label": "C2"}],
        "used_chunks": [
            {"label": "C2", "chunk_id": other["chunk_id"]},
            {"label": "C1", "chunk_id": CHUNK["chunk_id"]},
        ],
        "validation_errors": [],
        "valid": True,
    }
    chunks = {CHUNK["chunk_id"]: CHUNK, other["chunk_id"]: other}
    add_citations(record, chunks, PASSAGES, {"lib": SOURCE})

    assert [citation["label"] for citation in record["citations"]] == ["C1", "C2"]


def test_source_manifest_gives_citation_metadata_for_every_source():
    sources = load_sources(PROJECT_ROOT)

    assert len(sources) == 6
    assert all(source["author"] and source["year"] for source in sources.values())
    assert sources["hesiod_theogony_heumann_2021_pdf"]["translator"] == (
        "Michael Heumann"
    )


@pytest.mark.skipif(
    not (PROJECT_ROOT / "data/chunks/chunk_manifest.json").is_file(),
    reason="Chunk corpus is not built",
)
def test_every_corpus_chunk_has_a_valid_citation():
    from mythosgraph.generation.citations import load_passages
    from mythosgraph.processing.chunk_pipeline import load_corpus_chunks

    chunks = load_corpus_chunks(PROJECT_ROOT)
    sources = load_sources(PROJECT_ROOT)
    passages = load_passages(PROJECT_ROOT, {chunk["source_id"] for chunk in chunks})
    errors = [
        error
        for chunk in chunks
        for error in build_citation("C1", chunk, passages, sources)[1]
    ]

    assert errors == []
