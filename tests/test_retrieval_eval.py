import json
from pathlib import Path

import pytest

from mythosgraph.embeddings.benchmark import load_benchmark_inputs, rank_by_scores
from mythosgraph.embeddings.models import CANDIDATES
from mythosgraph.evaluation.retrieval_eval import (
    QUERY_SET_PATH,
    check_labels_exist,
    evaluate_rankings,
    load_query_set,
    paired_bootstrap,
    query_metrics,
)
from mythosgraph.processing.chunk_pipeline import MANIFEST_PATH
from mythosgraph.retrieval.bm25 import BM25, tokenize

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE = "test_source"


def make_chunk(*passage_ids: str, text: str = "text") -> dict:
    return {
        "chunk_id": f"{passage_ids[0]}:chunk",
        "source_id": SOURCE,
        "passage_ids": [f"{SOURCE}:{passage_id}" for passage_id in passage_ids],
        "text": text,
    }


def write_query_set(tmp_path: Path, queries: list[dict]) -> Path:
    file_path = tmp_path / "queries.json"
    file_path.write_text(
        json.dumps(
            {
                "query_set_version": "1.0",
                "label_sources": [SOURCE],
                "queries": queries,
            }
        ),
        encoding="utf-8",
    )
    return file_path


def test_query_metrics_score_first_relevant_rank_and_label_recall():
    ranked = [
        make_chunk("1.1"),
        make_chunk("2.1"),
        make_chunk("2.2", "2.3"),
        make_chunk("2.1"),
    ]
    metrics = query_metrics(ranked, [f"{SOURCE}:2.1", f"{SOURCE}:2.3"])

    assert metrics["first_relevant_rank"] == 2
    assert metrics["hit@1"] == 0
    assert metrics["hit@5"] == 1
    assert metrics["mrr@10"] == 0.5
    assert metrics["label_recall@10"] == 1.0
    assert 0 < metrics["ndcg@10"] < 1


def test_query_metrics_count_attached_notes_only_when_asked():
    ranked = [make_chunk("2.1:note:1"), make_chunk("2.1")]
    relevant = [f"{SOURCE}:2.1"]

    assert query_metrics(ranked, relevant)["first_relevant_rank"] == 2
    assert query_metrics(ranked, relevant, include_notes=True)["mrr@10"] == 1.0
    assert query_metrics([make_chunk("3.1")], relevant)["mrr@10"] == 0.0


def test_evaluate_rankings_reports_strict_and_with_notes(tmp_path: Path):
    query_set = load_query_set(
        write_query_set(
            tmp_path,
            [
                {
                    "query_id": "q1",
                    "query": "who?",
                    "relevant_passage_ids": [f"{SOURCE}:1"],
                }
            ],
        )
    )
    report = evaluate_rankings(query_set, {"q1": [make_chunk("1:note:1")]})

    assert report["strict"]["aggregate"]["hit@10"] == 0
    assert report["with_notes"]["aggregate"]["hit@10"] == 1


def test_load_query_set_rejects_bad_labels(tmp_path: Path):
    duplicate = {
        "query_id": "q1",
        "query": "a",
        "relevant_passage_ids": [f"{SOURCE}:1"],
    }
    note = {
        "query_id": "q2",
        "query": "a",
        "relevant_passage_ids": [f"{SOURCE}:1:note:1"],
    }
    outside = {"query_id": "q3", "query": "a", "relevant_passage_ids": ["other:1"]}

    with pytest.raises(ValueError, match="Duplicate query_id"):
        load_query_set(write_query_set(tmp_path, [duplicate, duplicate]))
    with pytest.raises(ValueError, match="body passages"):
        load_query_set(write_query_set(tmp_path, [note]))
    with pytest.raises(ValueError, match="outside label_sources"):
        load_query_set(write_query_set(tmp_path, [outside]))

    query_set = load_query_set(write_query_set(tmp_path, [duplicate]))
    with pytest.raises(ValueError, match="missing from the chunks"):
        check_labels_exist(query_set, [make_chunk("2")])


def test_paired_bootstrap_is_seeded_and_needs_the_same_queries():
    a = {"q1": {"mrr@10": 1.0}, "q2": {"mrr@10": 0.5}, "q3": {"mrr@10": 0.0}}
    b = {"q1": {"mrr@10": 0.5}, "q2": {"mrr@10": 0.5}, "q3": {"mrr@10": 0.0}}
    result = paired_bootstrap(a, b, samples=200)

    assert result == paired_bootstrap(a, b, samples=200)
    assert result["mean_difference"] == round(0.5 / 3, 4)
    assert result["ci95_low"] <= result["mean_difference"] <= result["ci95_high"]
    assert (result["a_better"], result["b_better"]) == (1, 0)

    with pytest.raises(ValueError, match="same queries"):
        paired_bootstrap(a, {"q1": {"mrr@10": 0.0}})


def test_bm25_prefers_documents_with_rare_query_terms():
    index = BM25(
        [
            "Zeus and Hera and the gods.",
            "Perseus cut off the head of Medusa.",
            "The gods feasted on Olympus.",
        ]
    )
    scores = index.scores("Who killed Medusa?")

    assert tokenize("Medusa's head") == ["medusa", "s", "head"]
    assert max(range(3), key=scores.__getitem__) == 1
    assert index.scores("unknownword") == [0.0, 0.0, 0.0]


def test_rank_by_scores_keeps_corpus_order_for_ties():
    chunks = [make_chunk("a"), make_chunk("b"), make_chunk("c")]
    ranked = rank_by_scores([0.5, 0.9, 0.5], chunks)

    assert [chunk["passage_ids"][0] for chunk in ranked] == [
        f"{SOURCE}:b",
        f"{SOURCE}:a",
        f"{SOURCE}:c",
    ]


def test_candidate_models_are_pinned_to_a_revision():
    assert CANDIDATES
    for spec in CANDIDATES.values():
        assert len(spec.revision) == 40
        assert not (spec.query_prompt and spec.query_prompt_name)


@pytest.mark.skipif(
    not (PROJECT_ROOT / MANIFEST_PATH).is_file(),
    reason="local chunk corpus is not available",
)
def test_real_query_set_labels_are_covered_by_the_corpus():
    chunks, query_set, indices = load_benchmark_inputs(PROJECT_ROOT)
    label_sources = set(query_set["label_sources"])

    assert len(query_set["queries"]) == 45
    assert indices and all(chunks[i]["source_id"] in label_sources for i in indices)
    assert (PROJECT_ROOT / QUERY_SET_PATH).is_file()
