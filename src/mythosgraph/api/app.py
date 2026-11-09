"""FastAPI routes over the existing evidence-validated hybrid pipeline."""

from __future__ import annotations

import json
import os
import time
from contextlib import ExitStack, asynccontextmanager, contextmanager
from pathlib import Path
from threading import Lock
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from neo4j.exceptions import DriverError, Neo4jError
from openai import APIError, APITimeoutError
from pydantic import BaseModel, ConfigDict, Field
from qdrant_client.http.exceptions import ResponseHandlingException, UnexpectedResponse

from mythosgraph.extraction.entity_resolution import load_entity_registry
from mythosgraph.graph.connection import Neo4jConfig, connect
from mythosgraph.graph.queries import prepare_query, query_graph
from mythosgraph.hybrid.answer_generation import HybridOpenAIClient
from mythosgraph.hybrid.pipeline import answer_hybrid, explore_hybrid
from mythosgraph.hybrid.vector_retrieval import VectorRetriever
from mythosgraph.retrieval.qdrant_store import DEFAULT_QDRANT_URL

ROOT = Path(__file__).resolve().parents[3]
SOURCE_FIELDS = (
    "source_id",
    "title",
    "target_work",
    "author",
    "translator",
    "year",
    "publisher",
    "language",
    "format",
    "source_url",
    "license",
    "license_url",
    "license_status",
    "redistribution_status",
)
Relation = Literal["parents", "children", "siblings", "spouses", "claims"]


class ServiceUnavailable(Exception):
    """A local dependency required for this request is not ready."""


class AskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=4000)


class _LazyModel:
    def __init__(self, model: str | None):
        self.model = model

    def generate(self, *args):
        if not self.model or not os.getenv("OPENAI_API_KEY"):
            raise ServiceUnavailable(
                "Set MYTHOSGRAPH_MODEL and OPENAI_API_KEY to generate live answers."
            )
        return HybridOpenAIClient(
            self.model,
            max_output_tokens=int(os.getenv("MYTHOSGRAPH_MAX_OUTPUT_TOKENS", "1024")),
        ).generate(*args)


class RequestBudget:
    """A small process-local budget for a temporary one-reviewer demo."""

    def __init__(self):
        self.per_minute = int(os.getenv("MYTHOSGRAPH_REQUESTS_PER_MINUTE", "6"))
        self.total_limit = int(os.getenv("MYTHOSGRAPH_TOTAL_REQUESTS", "100"))
        self.max_chars = int(os.getenv("MYTHOSGRAPH_MAX_QUESTION_CHARS", "400"))
        if (
            self.per_minute < 1
            or self.total_limit < 1
            or not 1 <= self.max_chars <= 4000
        ):
            raise ValueError("Invalid MythosGraph request limits")
        self.times: list[float] = []
        self.count = 0
        self.lock = Lock()

    def take(self, question: str) -> None:
        if len(question) > self.max_chars:
            raise HTTPException(status_code=422, detail="Question is too long.")
        now = time.monotonic()
        with self.lock:
            self.times = [stamp for stamp in self.times if now - stamp < 60]
            if self.count >= self.total_limit:
                raise HTTPException(status_code=429, detail="Demo request cap reached.")
            if len(self.times) >= self.per_minute:
                raise HTTPException(
                    status_code=429, detail="Demo rate limit reached; wait one minute."
                )
            self.count += 1
            self.times.append(now)


class ApiService:
    """Hold the local catalog and reuse the expensive vector retriever."""

    def __init__(self, root: Path = ROOT):
        self.root = root
        load_dotenv(root / ".env")
        self.registry = load_entity_registry(root / "data/entity_registry.json")
        manifest = json.loads((root / "data/sources.json").read_text(encoding="utf-8"))
        self.sources = {
            source["source_id"]: {
                field: source[field] for field in SOURCE_FIELDS if field in source
            }
            for source in manifest["sources"]
        }
        self._vector: VectorRetriever | None = None
        self._vector_lock = Lock()
        self._ask_lock = Lock()
        self._llm = _LazyModel(os.getenv("MYTHOSGRAPH_MODEL"))

    def close(self) -> None:
        with self._vector_lock:
            if self._vector is not None:
                self._vector.close()
                self._vector = None

    def vector(self) -> VectorRetriever:
        with self._vector_lock:
            if self._vector is None:
                try:
                    self._vector = VectorRetriever.from_project(
                        self.root,
                        url=os.getenv("QDRANT_URL", DEFAULT_QDRANT_URL),
                        device=os.getenv("MYTHOSGRAPH_DEVICE", "mps"),
                    )
                except (
                    OSError,
                    ValueError,
                    RuntimeError,
                    ResponseHandlingException,
                    UnexpectedResponse,
                ) as exc:
                    raise ServiceUnavailable(
                        "Qdrant or the local embedding corpus is unavailable."
                    ) from exc
            return self._vector

    @contextmanager
    def graph(self, *, required: bool):
        """Keep connection failures optional for /ask, explicit for /relations."""
        with ExitStack() as stack:
            driver = None
            database = "neo4j"
            try:
                config = Neo4jConfig.from_environment()
                database = config.database
                driver = stack.enter_context(connect(config))
            except (ValueError, DriverError, Neo4jError, OSError) as exc:
                if required:
                    raise ServiceUnavailable("Neo4j is unavailable.") from exc
            yield driver, database

    def ask(self, question: str) -> dict:
        # The M1/8 GB target cannot safely load or run concurrent encoders.
        if not self._ask_lock.acquire(blocking=False):
            raise HTTPException(
                status_code=429,
                detail="Another question is running; try again shortly.",
            )
        try:
            with self.graph(required=False) as (driver, database):
                return answer_hybrid(
                    question,
                    self.registry,
                    self.vector(),
                    self._llm,
                    driver,
                    database=database,
                )
        finally:
            self._ask_lock.release()

    def explore(self, question: str) -> dict:
        """Search the same reviewed graph and corpus without a model call."""
        with self._ask_lock:
            with self.graph(required=False) as (driver, database):
                return explore_hybrid(
                    question,
                    self.registry,
                    self.vector(),
                    driver,
                    database=database,
                )

    def relations(self, entity_id: str, relation: Relation, limit: int) -> dict:
        prepare_query(relation, entity_id, limit)
        if entity_id not in self.registry.identities:
            raise KeyError(entity_id)
        with self.graph(required=True) as (driver, database):
            return query_graph(
                driver, relation, entity_id, limit=limit, database=database
            )


def create_app(service: ApiService | None = None) -> FastAPI:
    service = service or ApiService()
    budget = RequestBudget()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        service.close()

    app = FastAPI(title="MythosGraph API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "mythosgraph"}

    @app.post("/ask")
    def ask(request: AskRequest):
        budget.take(request.question)
        try:
            return service.ask(request.question)
        except ServiceUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except APITimeoutError as exc:
            raise HTTPException(
                status_code=504, detail="The answer model timed out."
            ) from exc
        except APIError as exc:
            raise HTTPException(
                status_code=502, detail="The answer model is unavailable."
            ) from exc

    @app.post("/explore")
    def explore(request: AskRequest):
        try:
            return service.explore(request.question)
        except ServiceUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get("/entities/{entity_id}")
    def entity(entity_id: str):
        identity = service.registry.identities.get(entity_id)
        if identity is None:
            raise HTTPException(
                status_code=404, detail="Entity is not in the curated registry."
            )
        return {
            "registry_version": "1.0",
            "entity_id": identity.entity_id,
            "canonical_name": identity.canonical_name,
            "entity_type": identity.entity_type,
            "relations_url": f"/relations?entity_id={identity.entity_id}",
        }

    @app.get("/relations")
    def relations(
        entity_id: str,
        relation: Relation = "claims",
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
    ):
        try:
            return service.relations(entity_id, relation, limit)
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail="Entity is not in the curated registry."
            ) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except ServiceUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except (DriverError, Neo4jError) as exc:
            raise HTTPException(
                status_code=503, detail="Neo4j is unavailable."
            ) from exc

    @app.get("/sources/{source_id}")
    def source(source_id: str):
        record = service.sources.get(source_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Source is not in the catalog.")
        return record

    return app


app = create_app()
