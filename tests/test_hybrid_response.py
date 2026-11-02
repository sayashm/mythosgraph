from types import SimpleNamespace

import pytest
from test_conflict_presentation import linked_graph
from test_context_fusion import QUESTION, claim, graph, hit
from test_hybrid_answer_generation import FakeLLM, payload
from test_question_entity_linking import REGISTRY

from mythosgraph.hybrid.answer_generation import generate_answer
from mythosgraph.hybrid.context_fusion import fuse_context
from mythosgraph.hybrid.pipeline import answer_hybrid
from mythosgraph.hybrid.response import build_response, validate_response


def test_graph_answer_sections_and_references():
    fused = fuse_context(QUESTION, graph([claim()]))
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    result = build_response(QUESTION, fused, generated)
    assert {"Answer", "Sources", "Entities", "Relationships", "Conflicts"} <= set(
        result
    )
    assert len(result["Entities"]) == 2 and len(result["Relationships"]) == 1
    assert result["Relationships"][0]["evidence_label"] == result["Sources"][0]["label"]
    assert validate_response(result) == result


def test_reviewed_conflict_retains_both_accounts():
    fused = fuse_context(QUESTION, linked_graph())
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    result = build_response(QUESTION, fused, generated)
    assert len(result["Conflicts"][0]["accounts"]) == 2
    assert len(result["Relationships"]) == 2


def test_invalid_answer_withheld_but_evidence_remains():
    fused = fuse_context(QUESTION, graph([claim()]))
    result = build_response(
        QUESTION, fused, generate_answer(QUESTION, fused, FakeLLM(payload("E99")))
    )
    assert result["Answer"]["text"] is None
    assert not result["Answer"]["valid"]
    assert result["Sources"]
    assert "raw_output" not in result["Generation"]


def test_broken_references_and_mismatched_question_rejected():
    fused = fuse_context(QUESTION, graph([claim()]))
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    with pytest.raises(ValueError):
        build_response("other", fused, generated)
    result = build_response(QUESTION, fused, generated)
    result["Relationships"][0]["evidence_label"] = "E99"
    with pytest.raises(ValueError):
        validate_response(result)


def test_pipeline_empty_is_no_model_response():
    vector_client = SimpleNamespace(
        retrieve=lambda *a, **k: {"status": "empty", "results": []}
    )
    result = answer_hybrid("Who are parents of Zeus?", REGISTRY, vector_client)
    assert result["Answer"]["insufficient_evidence"]
    assert result["Sources"] == result["Relationships"] == []
    assert result["Retrieval"]["upstream_status"]["graph"] == "graph_unavailable"


def test_pipeline_vector_fallback_with_fake_model():
    question = "Who are parents of Zeus?"
    source_hit = hit("Cronus fathered Zeus.")
    vector_client = SimpleNamespace(
        retrieve=lambda *a, **k: {"status": "evidence", "results": [source_hit]}
    )
    value = payload()
    value["insufficient_evidence"] = True
    value["limitations"] = [
        "Graph evidence is unavailable; this answer uses the retrieved passage."
    ]
    result = answer_hybrid(question, REGISTRY, vector_client, FakeLLM(value))
    assert result["Answer"]["valid"] and "[E1]" in result["Answer"]["text"]
    assert result["Sources"][0]["kind"] == "vector"
    assert result["Entities"] == result["Relationships"] == []


def test_generation_record_cannot_claim_unvalidated_labels():
    fused = fuse_context(QUESTION, graph([claim()]))
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    generated["statements"][0]["evidence_labels"] = ["E99"]
    with pytest.raises(ValueError, match="evidence validation"):
        build_response(QUESTION, fused, generated)


def test_tracked_empty_example_and_schema():
    import json
    from pathlib import Path

    from jsonschema import Draft202012Validator

    root = Path(__file__).resolve().parents[1]
    schema = json.loads((root / "schemas/hybrid_response.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    sample = json.loads(
        (root / "schemas/examples/hybrid_empty_response.json").read_text()
    )
    assert validate_response(sample) == sample


def test_public_text_is_rebuilt_from_checked_statements():
    fused = fuse_context(QUESTION, graph([claim()]))
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    generated["answer"] = "Injected public answer without citations"
    result = build_response(QUESTION, fused, generated)
    assert "Injected" not in result["Answer"]["text"]
    assert "[E1]" in result["Answer"]["text"]


def test_generation_must_match_context_hash():
    fused = fuse_context(QUESTION, graph([claim()]))
    generated = generate_answer(QUESTION, fused, FakeLLM(payload()))
    generated["context_sha256"] = "wrong"
    with pytest.raises(ValueError, match="another evidence context"):
        build_response(QUESTION, fused, generated)
