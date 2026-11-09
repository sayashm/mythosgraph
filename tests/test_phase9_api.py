"""HTTP boundaries for the Phase 9.1 local API."""

import hashlib
from contextlib import contextmanager
from pathlib import Path

import httpx
from fastapi.testclient import TestClient
from openai import APITimeoutError

from mythosgraph.api.app import ApiService, ServiceUnavailable, _LazyModel, create_app

ROOT = Path(__file__).resolve().parents[1]


class EmptyRetriever:
    def retrieve(self, question, *, top_k=20, source_ids=None):
        return {"status": "empty", "results": [], "top_k": top_k}


class OnePassageRetriever:
    def retrieve(self, question, *, top_k=20, source_ids=None):
        text = "Rhea bore Zeus to Cronus."
        return {
            "status": "evidence",
            "top_k": top_k,
            "results": [
                {
                    "rank": 1,
                    "score": 0.9,
                    "chunk_id": "chunk:test",
                    "source_id": "hesiod_theogony_perseus_xml",
                    "text": text,
                    "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
                    "citation": {
                        "display": "Hesiod, Theogony, line 453",
                        "source": {"source_id": "hesiod_theogony_perseus_xml"},
                        "references": ["Theogony line 453"],
                        "passages": [
                            {
                                "passage_id": "passage:test",
                                "reference": "Theogony line 453",
                                "quote": text,
                            }
                        ],
                    },
                }
            ],
        }


@contextmanager
def no_graph(*, required):
    if required:
        raise ServiceUnavailable("Neo4j is unavailable.")
    yield None, "neo4j"


def test_catalog_routes_do_not_start_retrieval(monkeypatch):
    service = ApiService(ROOT)
    monkeypatch.setattr(
        service, "vector", lambda: (_ for _ in ()).throw(AssertionError("loaded"))
    )
    with TestClient(create_app(service)) as client:
        assert client.get("/health").json() == {
            "status": "ok",
            "service": "mythosgraph",
        }
        entity = client.get("/entities/entity:zeus")
        assert entity.status_code == 200
        assert entity.json()["canonical_name"] == "Zeus"
        assert client.get("/entities/entity:not_curated").status_code == 404
        source = client.get("/sources/hesiod_theogony_perseus_xml")
        assert source.status_code == 200
        assert source.json()["license_status"] == "provisionally_approved"
        assert "file_path" not in source.json()
        assert "download_url" not in source.json()
        assert client.get("/sources/missing").status_code == 404


def test_ask_keeps_no_evidence_as_no_answer(monkeypatch):
    service = ApiService(ROOT)
    monkeypatch.setattr(service, "vector", lambda: EmptyRetriever())
    monkeypatch.setattr(service, "graph", no_graph)
    with TestClient(create_app(service)) as client:
        response = client.post("/ask", json={"question": "Who are parents of Zeus?"})
        assert response.status_code == 200
        record = response.json()
        assert record["Answer"]["status"] == "insufficient_evidence"
        assert record["Answer"]["text"]
        assert record["Sources"] == []
        assert record["Relationships"] == []
        assert record["Retrieval"]["upstream_status"]["graph"] == "graph_unavailable"
        assert client.post("/ask", json={"question": "  "}).status_code == 422


def test_live_answer_requires_server_side_credentials(monkeypatch):
    service = ApiService(ROOT)
    monkeypatch.setattr(service, "vector", lambda: OnePassageRetriever())
    monkeypatch.setattr(service, "graph", no_graph)
    service._llm = _LazyModel("example-model")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with TestClient(create_app(service)) as client:
        response = client.post("/ask", json={"question": "Who bore Zeus?"})
        assert response.status_code == 503
        assert "OPENAI_API_KEY" in response.json()["detail"]


def test_demo_request_budget_limits_repeated_answers(monkeypatch):
    monkeypatch.setenv("MYTHOSGRAPH_REQUESTS_PER_MINUTE", "1")
    monkeypatch.setenv("MYTHOSGRAPH_TOTAL_REQUESTS", "2")
    monkeypatch.setenv("MYTHOSGRAPH_MAX_QUESTION_CHARS", "20")
    service = ApiService(ROOT)
    monkeypatch.setattr(service, "vector", lambda: EmptyRetriever())
    monkeypatch.setattr(service, "graph", no_graph)
    with TestClient(create_app(service)) as client:
        assert (
            client.post("/ask", json={"question": "Who bore Zeus?"}).status_code == 200
        )
        assert (
            client.post("/ask", json={"question": "Who bore Zeus?"}).status_code == 429
        )
        assert client.post("/ask", json={"question": "x" * 21}).status_code == 422


def test_relations_require_valid_id_and_live_graph(monkeypatch):
    service = ApiService(ROOT)
    monkeypatch.setattr(service, "graph", no_graph)
    with TestClient(create_app(service)) as client:
        invalid = client.get("/relations", params={"entity_id": "Zeus"})
        assert invalid.status_code == 422
        missing = client.get("/relations", params={"entity_id": "entity:not_curated"})
        assert missing.status_code == 404
        unavailable = client.get(
            "/relations", params={"entity_id": "entity:zeus", "relation": "parents"}
        )
        assert unavailable.status_code == 503
        assert (
            client.get(
                "/relations", params={"entity_id": "entity:zeus", "limit": 101}
            ).status_code
            == 422
        )


def test_ask_model_timeout_is_distinct_from_missing_evidence(monkeypatch):
    service = ApiService(ROOT)

    def timed_out(_question):
        raise APITimeoutError(request=httpx.Request("POST", "https://example.test"))

    monkeypatch.setattr(service, "ask", timed_out)
    with TestClient(create_app(service)) as client:
        response = client.post("/ask", json={"question": "Who are parents of Zeus?"})
    assert response.status_code == 504
    assert response.json() == {"detail": "The answer model timed out."}


def test_explore_returns_live_passage_without_answer_model(monkeypatch):
    service = ApiService(ROOT)
    monkeypatch.setattr(service, "vector", lambda: OnePassageRetriever())
    monkeypatch.setattr(service, "graph", no_graph)
    monkeypatch.setattr(
        service._llm,
        "generate",
        lambda *_args: (_ for _ in ()).throw(AssertionError("model called")),
    )
    with TestClient(create_app(service)) as client:
        response = client.post(
            "/explore", json={"question": "Who are the parents of Zeus?"}
        )
        assert response.status_code == 200
        record = response.json()
        assert record["Sources"][0]["data"]["origins"][0]["citation"][
            "display"
        ].endswith("line 453")
        assert record["Sources"][0]["kind"] == "vector"
        assert record["Generation"]["model"] is None
        assert record["Answer"]["statements"] == []
        assert record["Retrieval"]["upstream_status"]["graph"] == "graph_unavailable"
        assert client.post("/explore", json={"question": "  "}).status_code == 422
