# Phase 9.5 — run MythosGraph locally

This guide starts from a fresh checkout. It offers a quick, no-API-cost view
of the recorded pilot, followed by the full local retrieval and live-answer
stack. Run the commands from the repository root unless a command changes
directory. The site and API are local services; this is not a public deployment.

## Requirements and local data

- Python 3.12, `uv`, Node.js 20+ and npm. Docker with Compose is needed only
  for the server Qdrant or optional Neo4j paths below.
- Disk space for six source files, the pinned embedding model, local embeddings,
  and the Qdrant index. The model download and first encoding can take time.
- An OpenAI API key and a supported model name **only if you want live generated
  answers**. Each such question can incur API cost. Catalog checks and the
  recorded pilot make no model call.
- Access to the pinned `google/embeddinggemma-2` revision on Hugging Face. The
  running code loads this model from the **local cache only**. If its download
  requires account access, arrange that on Hugging Face before the cache step.

Raw editions, processed passages, chunks, embeddings, the Qdrant index and
the pilot run log are ignored by Git. The public checkout has the source
manifest, entity registry, schemas and the site's exported pilot JSON, but not
the raw corpus. The two PDFs have unresolved or limited redistribution terms;
the fetch script downloads directly from their recorded upstream URLs for
local processing and does not publish the files. Review
[source rights and provenance](source_review.md) before using or sharing data.

## 1. Open the recorded pilot without local databases

```bash
npm --prefix web ci
npm --prefix web run dev
```

Open `http://127.0.0.1:5173/mythosgraph-site/` and select a suggested question. These examples
use the tracked `web/src/data/*.json` exports and are labelled as recorded
pilot answers. Use `npm --prefix web run dev:live` with the live stack below
to send typed questions to `/api/ask`.
Do not run `web/scripts/export_data.py` on a fresh checkout: it expects the
ignored original pilot run log, while the tracked exports are sufficient for
this view.

## 2. Install Python and acquire the six exact source files

```bash
uv sync --locked
uv run python scripts/fetch_sources.py
uv run python scripts/validate_sources.py
```

The fetch command uses each `download_url` and local `file_path` in
`data/sources.json`. It keeps a valid existing file, refuses to overwrite a
changed one, downloads missing files to temporary paths, and installs them
only after the manifest SHA-256 and recorded Internet Archive SHA-1 checks
pass. `--verify-only` checks local files without networking. If an upstream
URL changes or returns different bytes, stop and investigate provenance;
do not change the manifest hash merely to make the check pass.

## 3. Build and audit the local text corpus

```bash
uv run python scripts/ingest_txt.py
uv run python scripts/ingest_tei.py
uv run python scripts/ingest_pdf.py
uv run python scripts/validate_ingestion.py
uv run python scripts/clean_pdf.py
uv run python scripts/build_chunks.py
uv run python scripts/validate_chunks.py
```

The current pinned files produce **2,756 canonical passages** from six
editions and **2,138 citation-safe chunks** after the PDF cleaning policy.
`clean_pdf.py` creates the separate cleaned PDF view and records exclusions;
the canonical ingestion outputs stay intact. A different count is a reason
to inspect the audit output before indexing. See the
[PDF footnote correction](pdf_footnote_fix.md) for the current corpus version.

## 4. Cache the pinned model and build embeddings

The model loader uses `local_files_only=True`, so cache the exact revision
before building vectors or starting live search:

```bash
uv run python - <<'PY'
from huggingface_hub import snapshot_download

snapshot_download(
    repo_id="google/embeddinggemma-2",
    revision="f9972ac22e696a105c482202646979e33e4b5a1e",
)
PY
```

On Apple Silicon, use the default MPS device. Stop running database containers
before the first embedding build on an 8 GB machine. On other machines use
`--device cpu --batch-size 4` and set `MYTHOSGRAPH_DEVICE=cpu` in `.env` later.

```bash
uv run python scripts/build_embeddings.py --device mps --batch-size 8
uv run python scripts/validate_embeddings.py
```

The build caches vectors under ignored `data/embeddings/`; a repeat with
unchanged source text reuses them. The audit checks the local chunk manifest,
model configuration, vector shape and hashes.

## 5. Index the vectors in local Qdrant

Choose **one** of these modes. The Docker server uses the same path as the
original evaluation. The on-disk mode needs no Docker and must have only one
Qdrant client process at a time.

Server mode:

```bash
docker compose up -d qdrant
uv run python scripts/index_qdrant.py
uv run python scripts/validate_qdrant_index.py
```

Qdrant binds only to `127.0.0.1:6333` and has no API key. Keep it running for
live questions. Alternatively, use the on-disk mode:

```bash
uv run python scripts/index_qdrant.py --local
uv run python scripts/validate_qdrant_index.py --local
```

For on-disk mode, set `QDRANT_URL=` (an empty value) in `.env` in step 6.
The API then opens ignored `data/qdrant/` instead of the Docker server. The
index command must finish before the API opens this store. In either mode,
`index_qdrant.py` creates the collection if needed and reconciles points with
the current chunks. The validator compares every point, payload and vector
to the audited artifacts. The expected current count is **2,138 points**.

## 6. Configure the API; optionally add Neo4j

```bash
cp .env.example .env
```

Edit the ignored `.env`: set `OPENAI_API_KEY` and `MYTHOSGRAPH_MODEL` for live
generated answers. Use `MYTHOSGRAPH_DEVICE=cpu` outside Apple Silicon.
`QDRANT_URL` defaults to `http://localhost:6333` for server mode; leave its
value empty for on-disk mode. Keep secrets out of the browser and Git.

Neo4j is optional for `/ask`. Without it, graph-ready questions report
`graph_unavailable` and use available vector evidence. If you want the local
source catalog and `/relations`, set a strong `NEO4J_PASSWORD` in `.env`, then:

```bash
docker compose up -d neo4j
uv run python scripts/check_neo4j.py --env-file .env
uv run python scripts/import_source_catalog.py --corpus-root . --env-file .env
```

This imports six **source metadata nodes only**. It does not approve or
import family claims; an empty accepted-relation query is expected. The
Neo4j data directory is ignored by Git. See [Neo4j setup](neo4j_setup.md)
for password persistence and memory notes.

## 7. Start API and site in separate terminals

Terminal A:

```bash
uv run uvicorn mythosgraph.api.app:app --host 127.0.0.1 --port 8000
```

Terminal B:

```bash
npm --prefix web run dev:live -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/`. The Vite server proxies `/api/*` to the
local API. A zero-cost process/catalog check is:

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/sources/hesiod_theogony_perseus_xml
```

`/health` checks the API process, **not** Qdrant, Neo4j or the answer model.
The selected Qdrant validator and optional Neo4j check above test those
services.
When you submit a typed question, the first request loads the local encoder
and may be slow. The page shows the checked answer, selected passages and
edition citations. Its live graph uses only accepted claims returned by
`/ask`. The `/graph` page searches the local corpus without an answer-model
call and displays any accepted claims returned by `/explore`. See
[API details](phase9_api.md) and [error states](phase9_errors.md).

## Stop and troubleshoot

Stop the API and Vite with Ctrl-C. If you started Docker containers, stop
them without deleting data:

```bash
docker compose stop qdrant neo4j
```

| Symptom | Check |
|---|---|
| Source hash mismatch | Compare the downloaded bytes and manifest URL/revision. Do not overwrite the manifest hash casually. |
| Model missing despite embeddings | The query encoder also loads the pinned model locally; rerun the cache step for the same revision. |
| `/health` works, typed question reports search unavailable | Run the validator for your chosen Qdrant mode. For server mode, check port 6333; for on-disk mode, check `QDRANT_URL=` and that no other process holds the store lock. |
| Graph database unavailable | Set `NEO4J_PASSWORD`, start Neo4j and run `check_neo4j.py`. Vector evidence can still be used. |
| Model unavailable or 503 | Check `MYTHOSGRAPH_MODEL` and `OPENAI_API_KEY` in the API process environment. |
| Browser timeout | The two-minute browser deadline does not guarantee the server stopped; inspect the API terminal before retrying. |

All source and model artifacts remain local. Do not publish raw PDFs, derived
text or an unauthenticated Qdrant/Neo4j port while their rights and access
conditions remain unresolved.

## What was verified for this guide

On the existing local corpus, `fetch_sources.py --verify-only` passed all six
source hashes. The ingestion, chunk and embedding audits reported 2,756
passages, 2,138 chunks and 2,138 vectors. The on-disk Qdrant validator checked
all 2,138 points, and the API successfully opened that local store. The source
fetch safeguards passed three focused tests; the Phase 9 API tests and web
build/lint also passed. The Docker server route and a fresh upstream download
were not rerun in this task, and no paid answer request was made.
