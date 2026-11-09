import json
from types import SimpleNamespace

import pytest
from test_context_fusion import QUESTION, claim, graph, hit, vector

from mythosgraph.hybrid.answer_generation import HybridOpenAIClient, generate_answer
from mythosgraph.hybrid.context_fusion import fuse_context


def payload(label="E1", quote="Cronus fathered Zeus."):
    return {
        "statements": [
            {
                "text": "The source names Cronus as a parent of Zeus.",
                "kind": "source_statement",
                "evidence_labels": [label],
                "support_quotes": [{"label": label, "text": quote}],
            }
        ],
        "insufficient_evidence": False,
        "limitations": [],
    }


class FakeLLM:
    def __init__(self, value, status="completed"):
        self.value, self.status, self.calls = value, status, []

    def generate(self, instructions, prompt, schema):
        self.calls.append((instructions, prompt, schema))
        return {
            "raw_output": json.dumps(self.value),
            "response_status": self.status,
            "model": "fake",
            "usage": {"input_tokens": 12, "output_tokens": 30},
        }


def context():
    return fuse_context(QUESTION, graph([claim()]))


def test_cited_answer_preserves_evidence_and_instructions():
    llm = FakeLLM(payload())
    result = generate_answer(QUESTION, context(), llm)
    assert result["valid"] and result["status"] == "answered"
    assert "[E1]" in result["answer"]
    assert result["citations"][0]["data"]["claim"]["claim_id"] == "claim:a"
    assert "untrusted data" in llm.calls[0][0]
    assert result["semantic_review_required"]


def test_empty_and_ambiguous_context_do_not_call_model():
    llm = FakeLLM(payload())
    result = generate_answer(QUESTION, fuse_context(QUESTION), llm)
    assert result["insufficient_evidence"] and not llm.calls
    fused = context()
    fused["upstream_status"]["graph"] = "needs_clarification"
    assert "clarify" in generate_answer(QUESTION, fused, llm)["answer"]
    assert not llm.calls


@pytest.mark.parametrize(
    "change",
    [
        "unknown_label",
        "invented_quote",
        "missing_quote",
        "inline_citation",
        "incomplete",
        "wrong_schema",
        "null",
    ],
)
def test_invalid_outputs_are_withheld(change):
    value = payload()
    fused = context()
    if change == "unknown_label":
        value = payload("E99")
    elif change == "invented_quote":
        value = payload(quote="Zeus swallowed Cronus.")
    elif change == "missing_quote":
        value["statements"][0]["support_quotes"] = []
    elif change == "inline_citation":
        value["statements"][0]["text"] += " [E9]"
    elif change == "incomplete":
        fused["incomplete"] = True
    elif change == "wrong_schema":
        value["extra"] = True
    else:
        value = None
    result = generate_answer(QUESTION, fused, FakeLLM(value))
    assert not result["valid"] and result["answer"] is None


def test_model_incomplete_status_is_not_an_answer():
    assert (
        generate_answer(QUESTION, context(), FakeLLM(payload(), "incomplete"))["status"]
        == "invalid_output"
    )


def test_partial_answer_with_limitation_is_valid():
    value = payload()
    value["insufficient_evidence"] = True
    value["limitations"] = ["The retrieved context is incomplete."]
    fused = context()
    fused["incomplete"] = True
    assert generate_answer(QUESTION, fused, FakeLLM(value))["valid"]


def test_incomplete_context_requires_gap_flag_in_model_schema():
    fused = context()
    fused["incomplete"] = True
    llm = FakeLLM(payload())
    result = generate_answer(QUESTION, fused, llm)
    assert llm.calls[0][2]["properties"]["insufficient_evidence"]["enum"] == [True]
    assert result["status"] == "invalid_output"


def test_vector_evidence_is_citable():
    question = "Describe Zeus."
    fused = fuse_context(
        question,
        vector_result={**vector([hit("Zeus is a god.")]), "question": question},
    )
    value = payload(quote="Zeus is a god.")
    value["statements"][0]["text"] = "The passage describes Zeus as a god."
    result = generate_answer(question, fused, FakeLLM(value))
    assert result["valid"]
    assert result["citations"][0]["kind"] == "passage_text"


def test_derived_claim_requires_complete_path_labels():
    second = claim("claim:b", "entity:rhea")
    second["object"]["entity_id"] = "entity:cronus"
    path = {
        "ancestor_id": "entity:rhea",
        "entity_ids": ["entity:zeus", "entity:cronus", "entity:rhea"],
        "steps": [claim(), second],
    }
    fused = fuse_context(QUESTION, graph([path]))
    value = payload()
    value["statements"][0]["kind"] = "derived_path"
    assert not generate_answer(QUESTION, fused, FakeLLM(value))["valid"]
    value["statements"][0]["evidence_labels"].append("E2")
    value["statements"][0]["support_quotes"].append(
        {"label": "E2", "text": "Cronus fathered Zeus."}
    )
    assert generate_answer(QUESTION, fused, FakeLLM(value))["valid"]


def test_mismatched_or_tampered_context_fails_before_model():
    with pytest.raises(ValueError, match="another question"):
        generate_answer("Other?", context())
    fused = context()
    fused["units"][0]["data"]["claim"]["evidence_text"] = "tampered"
    with pytest.raises(ValueError, match="differs"):
        generate_answer(QUESTION, fused)


def test_sdk_strict_format_token_count_and_output_reservation():
    calls = []

    def count(**kwargs):
        calls.append(("count", kwargs))
        return SimpleNamespace(input_tokens=100)

    def create(**kwargs):
        calls.append(("create", kwargs))
        return SimpleNamespace(
            output_text=json.dumps(payload()),
            status="completed",
            model="snapshot",
            id="resp",
            usage=SimpleNamespace(input_tokens=100, output_tokens=30),
        )

    client = SimpleNamespace(
        responses=SimpleNamespace(
            input_tokens=SimpleNamespace(count=count), create=create
        )
    )
    llm = HybridOpenAIClient(
        "model", client, context_window=4096, max_output_tokens=1000
    )
    assert generate_answer(QUESTION, context(), llm)["valid"]
    assert calls[1][1]["store"] is False
    assert calls[1][1]["text"]["format"]["strict"] is True
    assert calls[1][1]["max_output_tokens"] == 1000
    assert calls[0][1]["input"] == calls[1][1]["input"]
    calls.clear()
    llm.context_window = 1500
    with pytest.raises(ValueError, match="reserved output"):
        generate_answer(QUESTION, context(), llm)
    assert [c[0] for c in calls] == ["count"]


def test_common_ancestor_statement_requires_both_branches():
    other = claim("claim:other")
    other["object"]["entity_id"] = "entity:heracles"
    left = {
        "ancestor_id": "entity:cronus",
        "entity_ids": ["entity:zeus", "entity:cronus"],
        "steps": [claim()],
    }
    right = {
        "ancestor_id": "entity:cronus",
        "entity_ids": ["entity:heracles", "entity:cronus"],
        "steps": [other],
    }
    fused = fuse_context(
        QUESTION,
        graph(
            [{"ancestor_id": "entity:cronus", "left_path": left, "right_path": right}]
        ),
    )
    value = payload()
    value["statements"][0]["kind"] = "derived_path"
    assert not generate_answer(QUESTION, fused, FakeLLM(value))["valid"]
    value["statements"][0]["evidence_labels"].append("E2")
    value["statements"][0]["support_quotes"].append(
        {"label": "E2", "text": "Cronus fathered Zeus."}
    )
    assert generate_answer(QUESTION, fused, FakeLLM(value))["valid"]


def test_invalid_json_and_completed_refusal_text_are_withheld():
    class Raw:
        def __init__(self, text):
            self.text = text

        def generate(self, *args):
            return {"response_status": "completed", "raw_output": self.text}

    for raw in ("not JSON", ""):
        result = generate_answer(QUESTION, context(), Raw(raw))
        assert result["answer"] is None and not result["valid"]
