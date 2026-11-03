"""HTTP boundaries for the Phase 9.1 local API."""

from contextlib import contextmanager
from pathlib import Path

import httpx
from fastapi.testclient import TestClient
from openai import APITimeoutError

from mythosgraph.api.app import ApiService, ServiceUnavailable, create_app

ROOT = Path(__file__).resolve().parents[1]


class EmptyRetriever:
    def retrieve(self, question, *, top_k=20, source_ids=None):
        return {"status": "empty", "results": [], "top_k": top_k}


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
