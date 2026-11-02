import copy
import hashlib
import json

import pytest

from mythosgraph.hybrid.context_fusion import fuse_context

QUESTION = "Who are parents of Zeus?"


def claim(identity="claim:a", parent="entity:cronus"):
    return {
        "subject": {"entity_id": parent},
        "claim": {
            "claim_id": identity,
            "predicate": "PARENT_OF",
            "evidence_text": "Cronus fathered Zeus.",
        },
        "object": {"entity_id": "entity:zeus"},
        "passage": {"passage_id": "source:1"},
        "source": {"source_id": "source"},
    }


def graph(rows, **extra):
    return {"question": QUESTION, "status": "evidence", "evidence": rows, **extra}


def hit(
    text="Some narrative evidence.", chunk_id="chunk:1", source_id="source", rank=1
):
    return {
        "text": text,
        "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "chunk_id": chunk_id,
        "rank": rank,
        "score": 0.9,
        "citation": {
            "source": {"source_id": source_id},
            "passages": [{"passage_id": source_id + ":1", "quote": text}],
        },
    }


def vector(rows):
    return {"question": QUESTION, "status": "evidence", "results": rows}


def test_fuses_channels_with_exact_rendered_budget():
    result = fuse_context(QUESTION, graph([claim()]), vector([hit()]), max_chars=1500)
    assert {u["kind"] for u in result["units"]} == {"claim", "passage_text"}
    assert result["char_count"] == len(result["rendered_context"]) <= 1500
    assert json.loads(result["rendered_context"])["evidence"] == result["units"]
    assert result == fuse_context(
        QUESTION, graph([claim()]), vector([hit()]), max_chars=1500
    )


def test_duplicate_claims_and_text_retain_all_origins():
    result = fuse_context(
        QUESTION,
        graph([claim(), claim()]),
        vector([hit(), hit(chunk_id="chunk:2", source_id="other", rank=2)]),
    )
    assert len(result["units"]) == 2
    assert result["duplicates_collapsed"] == 2
    assert len(result["units"][1]["data"]["origins"]) == 2
    assert (
        result["units"][1]["data"]["origins"][1]["citation"]["source"]["source_id"]
        == "other"
    )


def test_conflicting_assertions_are_not_collapsed():
    result = fuse_context(
        QUESTION, graph([claim(), claim("claim:b", "entity:poseidon")])
    )
    assert len(result["units"]) == 2


def test_claim_id_collision_is_rejected():
    with pytest.raises(ValueError, match="conflicting"):
        fuse_context(QUESTION, graph([claim(), claim(parent="entity:poseidon")]))


def test_ancestry_is_atomic_and_derived():
    second = claim("claim:b", "entity:rhea")
    second["object"]["entity_id"] = "entity:cronus"
    rows = [claim(), second]
    path = {
        "ancestor_id": "entity:rhea",
        "entity_ids": ["entity:zeus", "entity:cronus", "entity:rhea"],
        "steps": rows,
    }
    included = fuse_context(QUESTION, graph([path]))
    assert len(included["units"]) == 2
    assert included["paths"][0]["derived"]
    omitted = fuse_context(QUESTION, graph([path]), max_items=1)
    assert omitted["units"] == []
    assert omitted["paths"] == []
    assert omitted["incomplete"]


def test_shared_path_steps_are_reused():
    path = {
        "ancestor_id": "entity:cronus",
        "entity_ids": ["entity:zeus", "entity:cronus"],
        "steps": [claim()],
    }
    pair = {
        "ancestor_id": "entity:cronus",
        "left_path": path,
        "right_path": copy.deepcopy(path),
    }
    result = fuse_context(QUESTION, graph([pair]))
    assert len(result["units"]) == 1
    assert len(result["paths"][0]["supporting_paths"]) == 2


def test_oversized_unit_skips_without_truncating_quote():
    result = fuse_context(
        QUESTION,
        vector_result=vector(
            [hit("word " * 500), hit("small quote", "chunk:2", rank=2)]
        ),
        max_chars=700,
    )
    assert len(result["units"]) == 1
    assert result["units"][0]["data"]["text"] == "small quote"
    assert result["omitted"] and result["char_count"] <= 700


def test_failed_inputs_and_truncation_preserved():
    result = fuse_context(
        QUESTION,
        {"question": QUESTION, "status": "graph_unavailable"},
        {"question": QUESTION, "status": "invalid_evidence", "results": [hit()]},
    )
    assert result["status"] == "empty" and result["incomplete"]
    assert result["units"] == []
    assert fuse_context(QUESTION, graph([claim()], truncated=True))["incomplete"]


def test_mismatched_question_rejected():
    with pytest.raises(ValueError, match="another question"):
        fuse_context(QUESTION, vector_result={**vector([hit()]), "question": "other"})


def test_bad_vector_hash_rejected():
    bad = hit()
    bad["text_sha256"] = "wrong"
    with pytest.raises(ValueError, match="Invalid vector"):
        fuse_context(QUESTION, vector_result=vector([bad]))


@pytest.mark.parametrize(
    "options", [{"max_chars": 127}, {"max_items": True}, {"max_items": 51}]
)
def test_invalid_budgets(options):
    with pytest.raises(ValueError):
        fuse_context(QUESTION, **options)


def test_inconsistent_path_rejected():
    path = {
        "ancestor_id": "entity:cronus",
        "entity_ids": ["entity:zeus", "entity:cronus"],
        "steps": [claim()],
    }
    path["steps"][0]["object"]["entity_id"] = "entity:other"
    with pytest.raises(ValueError, match="steps"):
        fuse_context(QUESTION, graph([path]))


def test_near_duplicate_text_and_attributed_claims_remain_distinct():
    a, b = claim(), claim("claim:alternative")
    b["claim"]["attribution_text"] = "Some say"
    result = fuse_context(
        QUESTION,
        graph([a, b]),
        vector([hit("Zeus is a god."), hit("Zeus is the god.", "chunk:2", rank=2)]),
    )
    assert len(result["units"]) == 4


def test_input_is_not_mutated_and_metadata_survives():
    supplied = graph([claim()], plan={"status": "ready"})
    before = copy.deepcopy(supplied)
    result = fuse_context(QUESTION, supplied)
    assert supplied == before
    assert result["retrieval_metadata"]["graph"]["plan"] == {"status": "ready"}
