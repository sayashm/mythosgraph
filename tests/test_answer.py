import json
from types import SimpleNamespace

import pytest

from mythosgraph.generation.answer import (
    ANSWER_LOG_PATH,
    ANSWER_SCHEMA,
    INSTRUCTIONS,
    PROMPT_VERSION,
    LLMResponse,
    OpenAIClient,
    answer_question,
    append_answer_log,
    build_prompt,
    check_answer,
    select_context,
)

STORY = (
    "Prometheus moulded men out of water and earth and gave them also fire, "
    "which, unknown to Zeus, he had hidden in a stalk of fennel. But when Zeus "
    "learned of it, he ordered Hephaestus to nail his body to Mount Caucasus."
)


def result(chunk_id: str, text: str, source_id: str = "library_xml") -> dict:
    return {
        "chunk_id": chunk_id,
        "source_id": source_id,
        "references": [f"ref {chunk_id}"],
        "score": 0.8,
        "text": text,
    }


RESULTS = [
    result("xml:1", STORY),
    # The PDF edition of the same translation, cut at another point.
    result("pdf:1", "and earth and gave them also fire, " + STORY[60:], "library_pdf"),
    result("txt:1", "Zeus bound ready-witted Prometheus with inextricable bonds."),
    result("xml:2", "Deucalion married Pyrrha, the daughter of Epimetheus."),
]


class FakeLLM:
    def __init__(self, payload):
        self.text = payload if isinstance(payload, str) else json.dumps(payload)
        self.calls = []

    def generate(self, instructions, prompt, schema):
        self.calls.append((instructions, prompt, schema))
        return LLMResponse(self.text, "fake-model", 1200, 80)


def test_select_context_drops_parallel_copies_and_keeps_rank_order():
    context = select_context(RESULTS, limit=3)

    assert [item["chunk_id"] for item in context] == ["xml:1", "txt:1", "xml:2"]
    assert len(select_context(RESULTS, limit=1)) == 1


def test_prompt_labels_each_passage_with_source_and_references():
    prompt = build_prompt("Why?", select_context(RESULTS, limit=2))

    assert prompt.startswith("Source passages:")
    assert "[C1] library_xml | ref xml:1\n" + STORY in prompt
    assert "[C2] library_xml | ref txt:1" in prompt
    assert prompt.endswith("Question: Why?")


@pytest.mark.parametrize(
    ("payload", "errors"),
    [
        (
            {
                "answer": "Fire [C1].",
                "insufficient_evidence": False,
                "used_passages": ["C1"],
            },
            [],
        ),
        ({"answer": "No.", "insufficient_evidence": True, "used_passages": []}, []),
        (
            {"answer": "Fire.", "insufficient_evidence": False, "used_passages": []},
            ["answer cites no passage"],
        ),
        (
            {
                "answer": "Fire [C9].",
                "insufficient_evidence": False,
                "used_passages": ["C9"],
            },
            ["unknown passages ['C9']"],
        ),
        (
            {
                "answer": "Fire [C1].",
                "insufficient_evidence": False,
                "used_passages": ["C2"],
            },
            ["cited ['C1'] but listed ['C2'] in used_passages"],
        ),
    ],
)
def test_check_answer(payload, errors):
    assert check_answer(payload, RESULTS[:2]) == errors


def test_answer_question_records_answer_citations_usage_and_cost():
    llm = FakeLLM(
        {
            "answer": "He gave men fire against Zeus' will [C1]. Zeus bound him [C2].",
            "insufficient_evidence": False,
            "used_passages": ["C1", "C2"],
        }
    )
    record = answer_question(
        "Why was Prometheus punished?", RESULTS, llm, 3, (2.0, 8.0)
    )

    instructions, prompt, schema = llm.calls[0]
    assert instructions == INSTRUCTIONS
    assert schema == ANSWER_SCHEMA
    assert "pdf:1" not in prompt and "ref pdf:1" not in prompt
    assert record["valid"] is True
    assert record["prompt_version"] == PROMPT_VERSION
    assert record["model"] == "fake-model"
    assert [chunk["chunk_id"] for chunk in record["used_chunks"]] == ["xml:1", "txt:1"]
    assert [entry["label"] for entry in record["context"]] == ["C1", "C2", "C3"]
    assert record["usage"] == {"input_tokens": 1200, "output_tokens": 80}
    assert record["cost_usd"] == pytest.approx((1200 * 2.0 + 80 * 8.0) / 1e6)
    assert record["retrieved_candidates"] == 4


def test_answer_question_flags_output_that_is_not_schema_json():
    record = answer_question("Why?", RESULTS, FakeLLM("Because of fire."))

    assert record["valid"] is False
    assert record["answer"] == "Because of fire."
    assert record["used_chunks"] == []
    assert record["cost_usd"] is None
    assert "not valid JSON" in record["validation_errors"][0]


def test_openai_client_requests_strict_json_and_does_not_store():
    captured = {}

    def create(**kwargs):
        captured.update(kwargs)
        return SimpleNamespace(
            output_text='{"answer": "x"}',
            model="gpt-test-2026",
            usage=SimpleNamespace(input_tokens=10, output_tokens=2),
        )

    fake_sdk = SimpleNamespace(responses=SimpleNamespace(create=create))
    response = OpenAIClient("gpt-test", client=fake_sdk).generate(
        "rules", "prompt", ANSWER_SCHEMA
    )

    assert captured["model"] == "gpt-test"
    assert captured["instructions"] == "rules"
    assert captured["input"] == "prompt"
    assert captured["store"] is False
    assert captured["text"]["format"]["strict"] is True
    assert captured["text"]["format"]["schema"] == ANSWER_SCHEMA
    assert response == LLMResponse('{"answer": "x"}', "gpt-test-2026", 10, 2)


def test_answer_log_appends_one_json_line_per_answer(tmp_path):
    append_answer_log(tmp_path, {"question": "one"})
    path = append_answer_log(tmp_path, {"question": "two"})

    assert path == tmp_path / ANSWER_LOG_PATH
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["question"] for line in lines] == ["one", "two"]
