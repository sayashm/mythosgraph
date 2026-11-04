# Phase 9.1 — local FastAPI interface

The API exposes the existing Phase 7 hybrid response contract without creating or
approving graph claims. It is intended for local use while source redistribution
rights and the public deployment policy remain under review.

## Start

For a fresh checkout, follow the [complete local run guide](phase9_local_run.md)
to acquire and audit the six sources, chunks, model cache and Qdrant index.
Once those artifacts are ready, start Qdrant with
`docker compose up -d qdrant`, or build its on-disk mode with `--local` and
leave `QDRANT_URL=` empty. Copy `.env.example` to `.env`, supply an OpenAI
key and set `MYTHOSGRAPH_MODEL` to the model you want to pay for. Set
`MYTHOSGRAPH_DEVICE=cpu` on machines without Apple Silicon. Neo4j is optional
for `/ask` and `/explore`; set its four environment variables if it is available. Without it,
relational questions use vector evidence and the response reports
`graph_unavailable`. `/relations` requires Neo4j.

```bash
uv sync
uv run uvicorn mythosgraph.api.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the generated endpoint reference.
The API permits requests from the Vite development origins on port 5173.
The React site sends typed questions to this API and keeps the recorded pilot
answers as separate examples; see [phase9_ui.md](phase9_ui.md).

## Endpoints

| Route | Result |
|---|---|
| `GET /health` | Cheap liveness response. It does not probe Qdrant, Neo4j or OpenAI. |
| `POST /ask` | Validated Phase 7 hybrid response with `Answer`, `Sources`, `Entities`, `Relationships`, `Conflicts`, `Retrieval` and `Generation`. Request: `{"question":"Who are parents of Zeus?"}`. |
| `POST /explore` | The same checked evidence graph and provenance from local retrieval, with no answer generation or OpenAI call. Request body matches `/ask`; `Answer` states that this is an evidence preview. |
| `GET /entities/{id}` | Curated entity identity and a URL for its relations. An absent registry entry is 404. |
| `GET /relations?entity_id=entity:zeus&relation=parents&limit=25` | Accepted, explicit, source-backed Neo4j claim rows. `relation` can be `parents`, `children`, `siblings`, `spouses` or `claims`; `limit` is 1–100. |
| `GET /sources/{id}` | Source catalog and licence metadata. Internal file paths and download URLs are withheld. |

Example:

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS http://127.0.0.1:8000/sources/hesiod_theogony_perseus_xml
curl -sS -X POST http://127.0.0.1:8000/explore \
  -H 'Content-Type: application/json' \
  -d '{"question":"How did Perseus kill Medusa?"}'
curl -sS -X POST http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Who are parents of Zeus?"}'
```

`/explore` never calls OpenAI and keeps the same bounded retrieval, citation
and approved-claim gates as `/ask`. `/ask` does not call OpenAI when no evidence is selected. With evidence, it
requires both `MYTHOSGRAPH_MODEL` and `OPENAI_API_KEY`. The full validated
response is returned unchanged, including citation labels and the retrieval
states needed by the UI. A valid `insufficient_evidence` answer is different
from a model or service failure. The model output still needs semantic review;
structural citation checks do not prove that every sentence follows from its
evidence. The deployed Neo4j catalog has no approved family claims yet, so an
empty `/relations` result is expected until human review and import.

The Qdrant vector retriever and embedding model load on the first `/ask` or
`/explore`, not
at API startup. The API keeps one retriever for subsequent requests, runs live
questions one at a time on the 8 GB target, and closes the retriever at shutdown.
`/health`, `/entities` and `/sources` work without loading it.
Malformed input receives 422, unknown catalog IDs receive 404, missing local
dependencies receive 503, and a timed-out answer model receives 504. A failed
optional Neo4j read on `/ask` is reported in the successful response's
`Retrieval.upstream_status.graph`; it does not discard available vector
evidence. The [error-state guide](phase9_errors.md) describes the UI behavior.

## Checks

`uv run pytest -q tests/test_phase9_api.py` exercises the HTTP boundaries with
no paid model calls. It verifies that a question with no evidence remains an
explicit no-answer, and that source metadata excludes local file locations.
