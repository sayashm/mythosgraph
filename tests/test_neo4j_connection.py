import pytest

from mythosgraph.graph.connection import Neo4jConfig, connect


def test_remote_requires_verified_tls(monkeypatch):
    monkeypatch.setenv("NEO4J_PASSWORD", "test-password")
    monkeypatch.setenv("NEO4J_URI", "bolt://remote.example:7687")
    with pytest.raises(ValueError, match="TLS"):
        Neo4jConfig.from_environment()
    monkeypatch.setenv("NEO4J_URI", "neo4j+s://remote.example")
    assert "test-password" not in repr(Neo4jConfig.from_environment())


def test_missing_password_fails(monkeypatch):
    monkeypatch.delenv("NEO4J_PASSWORD", raising=False)
    with pytest.raises(ValueError):
        Neo4jConfig.from_environment()


def test_driver_closes_on_connectivity_failure(monkeypatch):
    class Driver:
        closed = False

        def verify_connectivity(self):
            raise RuntimeError("unavailable")

        def close(self):
            self.closed = True

    driver = Driver()
    monkeypatch.setattr(
        "mythosgraph.graph.connection.GraphDatabase.driver", lambda *a, **k: driver
    )
    with pytest.raises(RuntimeError):
        with connect(Neo4jConfig("bolt://localhost", "neo4j", "test")):
            pass
    assert driver.closed
