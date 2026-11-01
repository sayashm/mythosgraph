"""Authenticated Neo4j connections with verified TLS for remote hosts."""

import os
from contextlib import contextmanager
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from neo4j import GraphDatabase


@dataclass(frozen=True)
class Neo4jConfig:
    uri: str
    username: str
    password: str = field(repr=False)
    database: str = "neo4j"

    @classmethod
    def from_environment(cls):
        config = cls(
            os.getenv("NEO4J_URI", "bolt://localhost:7687"),
            os.getenv("NEO4J_USERNAME", "neo4j"),
            os.getenv("NEO4J_PASSWORD", ""),
            os.getenv("NEO4J_DATABASE", "neo4j"),
        )
        parsed = urlsplit(config.uri)
        local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError(
                "Neo4j URI must not contain credentials, query, or fragment"
            )
        if (
            parsed.scheme not in ("bolt", "neo4j", "bolt+s", "neo4j+s")
            or not parsed.hostname
        ):
            raise ValueError("Unsupported Neo4j URI")
        if not local and parsed.scheme not in ("bolt+s", "neo4j+s"):
            raise ValueError("Remote Neo4j requires certificate-verified TLS")
        if not config.password or not config.username or not config.database:
            raise ValueError("Neo4j credentials and database are required")
        return config


@contextmanager
def connect(config=None):
    config = config or Neo4jConfig.from_environment()
    driver = GraphDatabase.driver(
        config.uri,
        auth=(config.username, config.password),
        connection_timeout=10,
        max_connection_pool_size=5,
        connection_acquisition_timeout=15,
    )
    try:
        driver.verify_connectivity()
        yield driver
    finally:
        driver.close()
