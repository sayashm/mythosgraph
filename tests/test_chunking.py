import json
from pathlib import Path

import pytest

from mythosgraph.ingestion.schema import PassageRecord
from mythosgraph.processing.chunk_pipeline import (
    MANIFEST_PATH,
    audit_chunk_corpus,
)
from mythosgraph.processing.chunk_quality import chunk_quality
from mythosgraph.processing.chunking import (
    FIXED_SIZE,
    RECURSIVE,
    SECTION_AWARE,
    STRATEGIES,
    ChunkingConfig,
    chunk_passages,
    sentence_boundaries,
    validate_chunks,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = "test_source"


def make_passage(locator: str, text: str, *, section: str | None = None):
    return {
        "schema_version": "1.0",
        "passage_id": f"{SOURCE_ID}:{locator}",
        "document_id": f"document:{SOURCE_ID}",
        "source_id": SOURCE_ID,
        "source_type": "xml",
        "language": "en",
        "reference": f"Library {locator}",
        "section": section,
        "page": None,
        "text": text,
    }


def make_pdf_passage(page: int, text: str, *, footnote: bool = False):
    suffix = f"page:{page}:footnotes" if footnote else f"page:{page}"
    return dict(
        make_passage(suffix, text, section="footnotes" if footnote else "primary_text"),
        source_type="pdf",
        reference=f"PDF page {page}",
        page=page,
    )


def sentences(prefix: str, count: int, words: int = 5) -> str:
    return " ".join(
        f"{prefix.capitalize()} " + " ".join(["word"] * (words - 1)) + "."
        for _ in range(count)
    )


def library_passages() -> list[PassageRecord]:
    return [
        make_passage("1.1.1", sentences("sky", 4), section="1.1.1"),
        make_passage("1.1.1:note:1", "Compare Hes. Th. 139ff.", section="footnotes"),
        make_passage("1.1.1:note:2", "See Paus. 1.2.3.", section="footnotes"),
        make_passage("1.1.2", sentences("earth", 4), section="1.1.2"),
        make_passage("1.2.1", sentences("zeus", 4), section="1.2.1"),
    ]


def assert_round_trip(chunks, passages):
    by_id = {passage["passage_id"]: passage for passage in passages}

    for chunk in chunks:
        texts = [
            by_id[span["passage_id"]]["text"][span["start"] : span["end"]]
            for span in chunk["spans"]
        ]
        assert chunk["text"] == "\n\n".join(texts)


def test_sentence_boundaries_skip_citation_abbreviations_and_initials():
    text = "Compare Hes. Th. 139ff. See J. G. Frazer. Then Zeus ruled."

    assert [text[:end] for end in sentence_boundaries(text)] == [
        "Compare Hes. Th. 139ff.",
        "Compare Hes. Th. 139ff. See J. G. Frazer.",
    ]


def test_fixed_size_uses_overlapping_word_windows_across_passages():
    passages = library_passages()
    config = ChunkingConfig(max_words=12, overlap_words=4)

    chunks = chunk_passages(passages, FIXED_SIZE, config)

    assert [chunk["word_count"] for chunk in chunks][:3] == [12, 12, 12]
    assert chunks[0]["chunk_id"] == f"{SOURCE_ID}:1.1.1:chunk:fixed_size:0"
    first_words = chunks[0]["text"].split()
    second_words = chunks[1]["text"].split()
    assert first_words[-4:] == second_words[:4]
    assert_round_trip(chunks, passages)


def test_recursive_respects_budget_and_prefers_block_boundaries():
    text = sentences("first", 2) + "\n\n" + sentences("second", 2)
    passages = [make_passage("1.1.1", text, section="1.1.1")]

    chunks = chunk_passages(
        passages, RECURSIVE, ChunkingConfig(max_words=12, overlap_words=0)
    )

    assert [chunk["text"] for chunk in chunks] == [
        sentences("first", 2),
        sentences("second", 2),
    ]


def test_section_aware_keeps_notes_apart_and_groups_by_chapter():
    passages = library_passages()

    chunks = chunk_passages(passages, SECTION_AWARE, ChunkingConfig(max_words=60))

    assert [chunk["passage_ids"] for chunk in chunks] == [
        [f"{SOURCE_ID}:1.1.1", f"{SOURCE_ID}:1.1.2"],
        [f"{SOURCE_ID}:1.1.1:note:1", f"{SOURCE_ID}:1.1.1:note:2"],
        [f"{SOURCE_ID}:1.2.1"],
    ]
    assert chunks[0]["references"] == ["Library 1.1.1", "Library 1.1.2"]
    assert chunks[0]["sections"] == ["1.1.1", "1.1.2"]
    metrics = chunk_quality(chunks, passages)
    assert metrics["mixed_note_body_chunks"] == 0
    assert metrics["cross_group_chunks"] == 0
    assert_round_trip(chunks, passages)


def test_section_aware_keeps_notes_without_parent_passage_separate():
    passages = [
        make_passage("theogony:1-25", sentences("muses", 2), section="1-25"),
        make_passage("theogony:note:1", "Note one.", section="footnotes"),
        make_passage("theogony:note:2", "Note two.", section="footnotes"),
    ]

    chunks = chunk_passages(passages, SECTION_AWARE)

    assert [len(chunk["passage_ids"]) for chunk in chunks] == [1, 1, 1]


def test_section_aware_balances_chunks_instead_of_leaving_a_short_tail():
    passages = [make_passage("1.1.1", sentences("sky", 5, words=4), section="1.1.1")]

    chunks = chunk_passages(
        passages, SECTION_AWARE, ChunkingConfig(max_words=16, overlap_words=0)
    )

    assert [chunk["word_count"] for chunk in chunks] == [12, 8]


def test_fixed_and_recursive_mix_notes_with_body_on_same_input():
    passages = library_passages()
    config = ChunkingConfig(max_words=60, overlap_words=10)

    for strategy in (FIXED_SIZE, RECURSIVE):
        metrics = chunk_quality(chunk_passages(passages, strategy, config), passages)
        assert metrics["mixed_note_body_chunks"] > 0


def test_validate_chunks_rejects_tampered_text_offsets_and_gaps():
    passages = library_passages()
    config = ChunkingConfig()
    chunks = chunk_passages(passages, SECTION_AWARE, config)

    tampered = [dict(chunks[0], text="changed"), *chunks[1:]]
    with pytest.raises(ValueError, match="does not match its spans"):
        validate_chunks(tampered, passages, config)

    bad_span = dict(chunks[0]["spans"][0], end=10_000)
    shifted = [dict(chunks[0], spans=[bad_span]), *chunks[1:]]
    with pytest.raises(ValueError, match="out of range"):
        validate_chunks(shifted, passages, config)

    with pytest.raises(ValueError, match="not fully covered"):
        validate_chunks(chunks[1:], passages, config)


def test_chunking_rejects_unknown_strategy_and_invalid_config():
    with pytest.raises(ValueError, match="Unknown chunking strategy"):
        chunk_passages(library_passages(), "semantic")

    with pytest.raises(ValueError, match="overlap_words"):
        ChunkingConfig(max_words=10, overlap_words=10)


@pytest.mark.skipif(
    not (PROJECT_ROOT / "data/processed/apollodorus_library.json").is_file(),
    reason="local processed Library output is not available",
)
def test_real_library_chunks_round_trip_for_every_strategy():
    passages = json.loads(
        (PROJECT_ROOT / "data/processed/apollodorus_library.json").read_text(
            encoding="utf-8"
        )
    )

    for strategy in STRATEGIES:
        chunks = chunk_passages(passages, strategy)
        assert_round_trip(chunks, passages)

    metrics = chunk_quality(chunk_passages(passages, SECTION_AWARE), passages)
    assert metrics["mixed_note_body_chunks"] == 0
    assert metrics["redundancy"] == 1.0


def test_chunks_record_content_kind_and_text_hash():
    passages = library_passages()

    chunks = chunk_passages(passages, SECTION_AWARE, ChunkingConfig(max_words=60))

    assert [chunk["content_kind"] for chunk in chunks] == ["body", "note", "body"]
    assert all(len(chunk["text_sha256"]) == 64 for chunk in chunks)

    mixed = chunk_passages(passages, FIXED_SIZE, ChunkingConfig(max_words=60))
    assert mixed[0]["content_kind"] == "mixed"

    tampered = [dict(chunks[0], content_kind="note"), *chunks[1:]]
    with pytest.raises(ValueError, match="content_kind is wrong"):
        validate_chunks(tampered, passages, ChunkingConfig(max_words=60))


def test_section_aware_keeps_sentence_across_pdf_page_break():
    passages = [
        make_pdf_passage(9, sentences("muses", 3) + " Then she bore"),
        make_pdf_passage(9, "1 A footnote.", footnote=True),
        make_pdf_passage(10, "the mountains. " + sentences("zeus", 3)),
        make_pdf_passage(11, sentences("gaia", 3)),
    ]
    config = ChunkingConfig(max_words=12, overlap_words=0)

    chunks = chunk_passages(passages, SECTION_AWARE, config)
    crossing = [chunk for chunk in chunks if len(chunk["pages"]) > 1]

    assert len(crossing) == 1
    assert crossing[0]["pages"] == [9, 10]
    assert crossing[0]["text"].endswith("Then she bore\n\nthe mountains.")
    assert all(chunk["pages"] != [10, 11] for chunk in chunks)
    metrics = chunk_quality(chunks, passages)
    assert metrics["cross_group_chunks"] == 0
    assert metrics["mixed_note_body_chunks"] == 0
    assert_round_trip(chunks, passages)


def test_section_aware_drops_page_glue_that_exceeds_the_budget():
    passages = [
        make_pdf_passage(9, "Sky " + " ".join(["word"] * 9)),
        make_pdf_passage(10, " ".join(["word"] * 10) + "."),
    ]

    chunks = chunk_passages(
        passages, SECTION_AWARE, ChunkingConfig(max_words=12, overlap_words=0)
    )

    assert [chunk["pages"] for chunk in chunks] == [[9], [10]]


def test_audit_chunk_corpus_requires_current_manifest(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="Missing chunk manifest"):
        audit_chunk_corpus(tmp_path)

    manifest_path = tmp_path / MANIFEST_PATH
    manifest_path.parent.mkdir(parents=True)
    manifest_path.write_text(json.dumps({"chunk_schema_version": "0.1"}))

    with pytest.raises(ValueError, match="Chunk manifest schema must be 1.0"):
        audit_chunk_corpus(tmp_path)


@pytest.mark.skipif(
    not (PROJECT_ROOT / MANIFEST_PATH).is_file(),
    reason="local chunk corpus is not available",
)
def test_real_chunk_corpus_passes_audit_gates():
    report = audit_chunk_corpus(PROJECT_ROOT)

    assert report["source_count"] == 6
    assert report["totals"]["mixed_note_body_chunks"] == 0
    assert report["totals"]["cross_group_chunks"] == 0
    assert all(all(source["gates"].values()) for source in report["sources"])
