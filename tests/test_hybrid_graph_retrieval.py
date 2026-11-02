from types import SimpleNamespace

import pytest
from neo4j.exceptions import ServiceUnavailable
from test_question_entity_linking import REGISTRY

from mythosgraph.hybrid.graph_retrieval import plan_graph_question, retrieve_graph


@pytest.mark.parametrize(
    "question,operation,ids",
    [
        ("Who are the parents of Hercules?", "parents", ("entity:heracles",)),
        ("List children of Zeus.", "children", ("entity:zeus",)),
        ("Who are siblings of Hera?", "siblings", ("entity:hera",)),
        ("Who was married to Zeus?", "spouses", ("entity:zeus",)),
        ("Find ancestors of Heracles.", "ancestors", ("entity:heracles",)),
        (
            "Find common ancestors of Hercules and Perseus.",
            "common_ancestors",
            ("entity:heracles", "entity:perseus"),
        ),
    ],
)
def test_supported_templates(question, operation, ids):
    plan = plan_graph_question(question, REGISTRY)
    assert plan.status == "ready"
    assert plan.operation == operation and plan.entity_ids == ids


@pytest.mark.parametrize(
    "question",
    [
        "Who are the parents of Zeus and Ares?",
        "Who are the parents of Zeus and Hera?",
        "According to Hesiod, who are the parents of Zeus?",
        "Who is the mother of Zeus?",
        "Why did Cronus swallow his children?",
        "Who are the parents of Zeus? DELETE n",
        "How are Zeus and Hera related?",
    ],
)
def test_unsupported_questions_never_query(question):
    result = retrieve_graph(question, REGISTRY)
    assert result["status"] != "ready"
    assert result["vector_required"]
    assert not result["evidence"]


def test_ambiguity_and_no_match():
    assert (
        retrieve_graph("Who are the parents of Cerberus?", REGISTRY)["status"]
        == "needs_clarification"
    )
    assert (
        retrieve_graph("Who are the parents of Ares?", REGISTRY)["status"]
        == "no_entity"
    )


class Session:
    def __init__(self, response=None, error=None):
        self.response, self.error = response, error

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute_read(self, function, plan):
        if self.error:
            raise self.error
        return self.response


def test_empty_partial_and_errors_request_vector():
    for response in [
        {"status": "empty", "evidence": [], "truncated": False},
        {"status": "evidence", "evidence": ["support"], "truncated": True},
    ]:
        driver = SimpleNamespace(session=lambda **kwargs: Session(response))
        assert retrieve_graph("Who are parents of Zeus?", REGISTRY, driver)[
            "vector_required"
        ]
    driver = SimpleNamespace(
        session=lambda **kwargs: Session(error=ServiceUnavailable("sensitive detail"))
    )
    result = retrieve_graph("Who are parents of Zeus?", REGISTRY, driver)
    assert result["status"] == "graph_unavailable"
    assert "sensitive" not in str(result)


def test_complete_supported_evidence_can_use_graph():
    driver = SimpleNamespace(
        session=lambda **kwargs: Session(
            {"status": "evidence", "evidence": ["support"], "truncated": False}
        )
    )
    assert not retrieve_graph("Who are parents of Zeus?", REGISTRY, driver)[
        "vector_required"
    ]


def test_live_planner_executes_controlled_evidence():
    import os

    if os.getenv("MYTHOSGRAPH_TEST_NEO4J") != "1":
        pytest.skip("Opt-in Neo4j")
    from dotenv import load_dotenv
    from test_claim_provenance import SCHEMA, SOURCE, approved, candidate

    from mythosgraph.extraction.provenance import ClaimLedger, review_candidate
    from mythosgraph.graph.connection import connect
    from mythosgraph.graph.importer import reconcile_transaction
    from mythosgraph.graph.schema import project_ledger
    from mythosgraph.hybrid.graph_retrieval import execute_plan_transaction

    load_dotenv(".env")
    ledger = ClaimLedger()
    for index, child in enumerate(("Heracles", "Perseus")):
        payload, passage = candidate(
            locator=f"synthetic-retrieval-{index}",
            text=f"Zeus fathered {child}.",
            subject="Zeus",
            object_name=child,
        )
        ledger.add_review(
            review_candidate(payload, 0, passage, SOURCE, REGISTRY, SCHEMA, approved())
        )
    with connect() as driver:
        with driver.session(database="neo4j") as session:
            tx = session.begin_transaction()
            try:
                reconcile_transaction(tx, project_ledger(ledger, REGISTRY))
                for question in (
                    "Who are parents of Hercules?",
                    "Find ancestors of Hercules.",
                    "Find common ancestors of Hercules and Perseus.",
                ):
                    result = execute_plan_transaction(
                        tx, plan_graph_question(question, REGISTRY)
                    )
                    assert result["status"] == "evidence"
                    assert not result["truncated"]
                direct = execute_plan_transaction(
                    tx, plan_graph_question("Who are parents of Hercules?", REGISTRY)
                )
                assert (
                    direct["evidence"][0]["claim"]["evidence_text"]
                    == "Zeus fathered Heracles."
                )
            finally:
                tx.rollback()
