# MythosGraph

MythosGraph is a local question-answering project for Greek mythology. It
searches six English editions, keeps passages tied to their source files, and
returns citations readers can inspect. Its hybrid pipeline can also retrieve
reviewed family claims from Neo4j. The last recorded local setup had six
source catalog records but **no approved family claims**, so its live answers
relied on text evidence. The evaluated run cannot demonstrate a graph benefit.

The [public portfolio](https://sayashm.github.io/mythosgraph-site/) replays a
recorded 24-question pilot and shows an extracted pilot claim graph. Its default
build has no backend. In local live mode, typed questions call the API and
`/graph` searches the local corpus without an answer-model call.
Tasks 9.1–9.7 are implemented locally. The [case study](docs/phase9_case_study.md)
reports the measured results and limits. Phase 9 closure awaits independent
fresh-checkout verification.

## Try the recorded pilot

The exported pilot JSON is tracked. This path needs Node.js 20+ and npm, but
no Python, database, model key or API charge:

```bash
npm --prefix web ci
npm --prefix web run dev -- --host 127.0.0.1
```

Open http://127.0.0.1:5173/mythosgraph-site/ and select a suggested question.
Typed questions need the live stack below. The older web/scripts/export_data.py expects an
ignored original pilot run log and is not a fresh-checkout setup step.

## Run live questions locally

Follow the [fresh-checkout local run guide](docs/phase9_local_run.md). It covers
Python 3.12 and uv, manifest-verified source acquisition, ingestion, PDF
cleaning, chunking, the pinned local model cache, embeddings, Qdrant, the
optional Neo4j catalog, FastAPI and React. Qdrant can use a loopback Docker
server or a single-process on-disk store without Docker.

After that setup, start the API and site in separate terminals:

```bash
# Terminal A
uv run uvicorn mythosgraph.api.app:app --host 127.0.0.1 --port 8000

# Terminal B
npm --prefix web run dev:live -- --host 127.0.0.1
```

Vite proxies /api/* to FastAPI. GET /health checks the API process, not
Qdrant, Neo4j or the answer model. A live answer with selected evidence needs
an OpenAI key and configured model and can incur API cost. The browser has a
two-minute request deadline; the server might continue after browser timeout.
See the [API contract](docs/phase9_api.md) and
[error-state guide](docs/phase9_errors.md).

## Architecture

```mermaid
flowchart LR
    A[Six manifest-pinned editions] --> B[Audited ingestion]
    B --> C[Canonical passages]
    C --> D[PDF clean view and chunking]
    D --> E[Pinned EmbeddingGemma vectors]
    E --> F[Qdrant]
    C --> G[Quote-only extraction proposals]
    G --> H[Mechanical checks and semantic review]
    H -->|accepted claims only| I[Neo4j]
    F --> J[Question routing and evidence fusion]
    I --> J
    J --> K[Grounded generation and response validation]
    K --> L[FastAPI /ask]
    L --> M[React and Cytoscape evidence view]
```

PDF, TEI XML and TXT ingestion produce citation-preserving passages. A
separate cleaned PDF view records every exclusion; section-aware chunking
produces the search corpus. The pinned google/embeddinggemma-2 model generates
768-dimensional vectors for Qdrant. Graph claims are source-scoped
**Entity → Claim → Entity** assertions linked to a passage and edition.
Extraction proposals need mechanical validation and semantic review before
acceptance; generating an answer never imports a claim. See the
[graph schema](docs/graph_schema.md) and
[hybrid response contract](docs/hybrid_response.md).

The live /ask route combines controlled graph plans with vector retrieval,
selects evidence within a context budget, asks the answer model to cite exact
support quotes, and validates the structured response. Sources retain edition
and passage provenance; Relationships contain only accepted claims; reviewed
alternative accounts remain separate. The UI opens each [E#] citation in a
source card and visualizes only evidence returned by that request. Neo4j is
optional for /ask and required for /relations. The
[live evidence graph](docs/phase9_graph.md) never promotes a name mention or
pilot edge into an approved relation.

| Layer | Main implementation |
| --- | --- |
| Ingestion and audit | Python 3.12, PyMuPDF, TEI/XML and TXT parsers |
| Retrieval | Sentence Transformers, Qdrant, controlled Neo4j queries |
| Answering and API | OpenAI Responses API, evidence validators, FastAPI |
| Interface | React, TypeScript, Vite, Cytoscape.js |
| Verification | Pytest, Ruff, corpus and index audits, web build and ESLint |

## Data and provenance

The [source manifest](data/sources.json) pins each file path, upstream URL or
revision, SHA-256 and rights-review status. The six editions are:

| Work and edition | Format | Current rights-review state |
| --- | --- | --- |
| Hesiod, *Theogony*, Evelyn-White via Project Gutenberg | TXT | Provisional; jurisdiction and Gutenberg terms review pending |
| Hesiod, *Theogony*, Evelyn-White via Perseus | TEI XML | Provisional CC BY-SA assessment; file exception review pending |
| Pseudo-Apollodorus, *Library*, Frazer via Perseus | TEI XML | CC BY-SA declared in XML |
| Pseudo-Apollodorus, *Epitome*, Frazer via Perseus | TEI XML | CC BY-SA declared in XML |
| Pseudo-Apollodorus, *Library* vol. I, Frazer scan | PDF | Digital-copy reuse unverified; local processing only |
| Hesiod, *Theogony*, Heumann translation | PDF | Item states CC BY-NC-SA; licence authority review pending |

The local corpus audit reports **2,756 canonical passages**, **2,138
citation-safe chunks** and **2,138 indexed vectors/points**. The PDF cleaning
view is separate from the canonical passages; these counts include the
[Frazer footnote correction](docs/pdf_footnote_fix.md). Raw files, processed
passages, embeddings, index storage and generated run logs are excluded from
Git. The repository tracks source metadata, evaluation questions/reviews,
schemas and small site exports. Read the [source review](docs/source_review.md)
before redistributing text or derived datasets.

## Recorded results

These figures belong to specific frozen runs. They do not establish that
hybrid retrieval is generally better than vector retrieval.

| Evaluation | Recorded result | Scope and interpretation |
| --- | --- | --- |
| [24-question vector pilot](docs/pilot_report.md) | 20 correct, 2 partly correct, 2 incorrect | Coding-agent review of recorded answers; not independent human assessment |
| [60-question paired baseline](docs/phase8_evaluation_metrics.md) | Strict correct: Vector 4/60, Graph 15/60, Hybrid 6/60 | Graph's 15 are abstentions on unanswerable questions; it answered 0/45 answerable questions |
| Exact passage Recall@20 | Vector and Hybrid 0.765; Graph 0 | Edition-specific gold-passage matching on 45 answerable questions |
| Citation meaning check | 24/40 Vector and 15/31 Hybrid emitted statements supported | Coding-agent judgment; structural quote checks alone do not prove meaning |
| Reviewed relation subset | 0/7 recall for all methods; precision undefined | Seven direct relations in six questions; full-set relation gold is absent |
| [100-passage extraction comparison](docs/phase8_local_cloud_extraction.md) | Local 0 fully anchored claims; cloud 238 anchored, 12 mechanically ready for review | No candidate was approved or imported into Neo4j |

Vector and Hybrid selected the same text evidence because the paired run's
Neo4j snapshot had no approved claim. Their different scores came from
separate model calls and different retrieval-status fields, not a measured
graph contribution. That run also produced **55 invalid Vector/Hybrid
outputs** under the response validator, mostly because incomplete context
was not flagged. See the [error analysis](docs/phase8_error_analysis.md) for
retrieval, context and attribution failures. The
[evaluation report](docs/phase8_evaluation_metrics.md) contains latency,
token counts and historical API cost estimates; those costs exclude local
infrastructure and review work.

## Limits and publication state

- The last recorded local Neo4j catalog had six source metadata records and no approved
  family claims or reviewed conflict links. The `/graph` explorer shows live
  text evidence without inventing family edges. Graph quality cannot yet be
  judged from live answers.
- The entity registry and controlled question grammar cover only a subset of
  names and relational phrasings. The Phase 8 graph planner had no executable
  plan on its 60 questions.
- A matching citation ID and exact quote are structural checks. The pilot and
  evaluation found incorrect attribution, unsupported inferences and missed
  passages. Live generated answer meaning has not been independently reviewed.
- The source set is six English editions, not an exhaustive mythology corpus.
  Different translations of one passage are not independent ancient accounts.
- Public deployment is not part of Phase 9.5. Source redistribution and
  attribution checks remain open, and the local Qdrant/Neo4j ports must not
  be exposed as public services without an access design.
- There is **no repository-level software LICENSE file yet**. Source editions
  have their own recorded terms and unresolved checks. The project does not
  present the corpus, exported snippets and Python code as one licensed work.

## Project map

| Path | Purpose |
| --- | --- |
| [src/mythosgraph/](src/mythosgraph/) | Ingestion, processing, retrieval, graph, answer validation and API code |
| [web/](web/) | React interface and tracked recorded-pilot exports |
| [data/sources.json](data/sources.json) | Versioned edition metadata, hashes and rights status |
| [data/eval/](data/eval/) | Tracked questions, answer labels and reviewed relation subset |
| [schemas/](schemas/) | Claim and public-response JSON schemas |
| [scripts/](scripts/) | Corpus, index, graph and evaluation commands |
| [docs/](docs/) | Methods, audits, local setup and reports |
| [tests/](tests/) | Unit, contract and opt-in integration checks |

## Checks

These focused checks use tracked files and temporary fixtures; they do not
download source editions or call an answer model:

```bash
uv sync --locked
uv run pytest -q tests/test_fetch_sources.py tests/test_phase9_api.py
npm --prefix web ci
npm --prefix web run build
npm --prefix web run lint
```

The full corpus, embedding and Qdrant audits require the local artifacts in
the [run guide](docs/phase9_local_run.md). Some integration tests also require
the optional running databases.

The [case study](docs/phase9_case_study.md) connects the problem, conditional
hypothesis, design decisions and recorded experiments. The
[local run guide](docs/phase9_local_run.md) is the starting point for running
the system from a fresh checkout; published evaluation summaries identify the
ignored run artifacts and their hashes.
