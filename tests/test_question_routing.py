import pytest

from mythosgraph.hybrid.routing import classify_question


@pytest.mark.parametrize(
    "question,category",
    [
        ("Who are the parents of Zeus?", "relational"),
        ("Who fathered Heracles?", "relational"),
        ("List the children of Rhea.", "relational"),
        ("Who was married to Ino?", "relational"),
        ("Are Hera and Zeus siblings?", "relational"),
        ("How are Perseus and Heracles related?", "relational"),
        ("Find their common ancestors.", "relational"),
        ("Why did Cronus swallow his children?", "hybrid"),
        ("Who are the parents of Zeus and why was he hidden?", "hybrid"),
        ("Do different sources disagree about parentage?", "hybrid"),
        ("According to Hesiod, who fathered Heracles?", "hybrid"),
        ("When did Heracles marry Hebe?", "hybrid"),
        ("What did Zeus do to his father?", "hybrid"),
        ("Describe the twelve labours of Heracles.", "narrative"),
        ("Why did Prometheus give humans fire?", "narrative"),
        ("Tell me about the Trojan War.", "narrative"),
        ("What happened to Actaeon?", "narrative"),
        ("Zeus?", "hybrid"),
        ("Who is Zeus?", "hybrid"),
        ("What is the capital of Belgium?", "hybrid"),
        ("پدر زئوس کیست؟", "relational"),
        ("چرا کرونوس فرزندانش را بلعید؟", "hybrid"),
        ("داستان پرومتئوس را توضیح بده", "narrative"),
        ("هراکلس و پرسئوس چه نسبتی دارند؟", "relational"),
    ],
)
def test_question_categories(question, category):
    result = classify_question(question)
    assert result.category == category
    assert result.router_version == "1.0"
    assert result == classify_question(question)
    assert result.reasons


def test_uncertainty_and_evidence_fallback():
    assert classify_question("Zeus?").uncertain
    result = classify_question("Who are the parents of Zeus?")
    assert result.retrieval == ("graph",)
    assert result.graph_fallback == "vector_if_no_supported_graph_evidence"
    assert classify_question("Tell me the story of Zeus.").retrieval == ("vector",)


@pytest.mark.parametrize("question", ["", "  ", None, "x" * 4001])
def test_invalid_input(question):
    with pytest.raises(ValueError):
        classify_question(question)
