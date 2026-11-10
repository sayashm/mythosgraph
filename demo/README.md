# MythosGraph private Docker demo

This package runs the existing retrieval, evidence validation, and OpenAI answer
pipeline behind a local React interface. It uses two explicitly CC BY-SA 4.0
Perseus XML editions of Pseudo-Apollodorus's *Library* and *Epitome*. The
document vectors come from the project's pinned EmbeddingGemma 2 model; the
same snapshot encodes new questions on CPU. No PDF text, provisional-license
editions, raw source files, approved graph claims, or API credentials are in
the package.

## Quick start

1. Install Docker Desktop or Docker Engine with Compose. Allocate at least
   6 GiB of memory to Docker; allow at least 12 GiB of free disk space for the
   package, temporary build layers, image layers, and Qdrant volume. Check
   that Docker Desktop's disk image also has room to grow.
2. If the project owner supplied a private `.env` file with the package, keep
   it in this directory. Otherwise copy `.env.example` to `.env` and enter an
   OpenAI project key in `OPENAI_API_KEY` and a model supported by the
   Responses API structured output in `MYTHOSGRAPH_MODEL`. Keep `.env` outside
   Git. A reviewer using an owner-supplied `.env` needs no OpenAI account.
3. In this directory run `docker compose up -d`. Compose builds the local API
   image on first use; use `docker compose up -d --build` after updating it.
4. Open http://localhost:3000. Use the Ask page for a new question. The
   recorded pilot answers are also available, clearly marked as recorded.
5. Stop with `docker compose down`. The Qdrant index persists in a named
   volume. Startup verifies the corpus, model hashes, and index; it rebuilds
   only the Qdrant index if needed, never the embeddings.

The startup command fails with a clear message if the key, model name, or
runtime artifacts are missing. Check `docker compose logs api` for errors.
The API and Qdrant ports are not published. Only the frontend is bound to
`127.0.0.1:3000`.

## Limits and costs

`.env.example` sets a 400-character question limit, 1,024 output-token limit,
six answer requests per minute, one concurrent answer, and 100 total answers
per API process. Change the `MYTHOSGRAPH_*` values in `.env` before startup.
The total cap resets when the API container restarts. These controls are for
a short, trusted review, not multi-user authentication. Every new question
can incur OpenAI charges. Use a separate restricted OpenAI project key with
an enforced spending limit if your account offers one.

Anyone who receives `.env` can read and use its API key, and their requests
are charged to the owner's project. Docker does not hide the key from the
recipient. Prefer a dedicated project key with a short expiration and an
enforced spend limit. Send the key only to a trusted reviewer, ideally through
a separate secure channel. Do not publish a package containing `.env` or
upload it to GitHub. After the review, revoke the key in the OpenAI dashboard.
For rotation, replace the value in `.env`, run
`docker compose up -d --force-recreate api`, and revoke the old key.

## What the live answer means

The browser calls the same-origin `/api/ask` endpoint. FastAPI uses the pinned
CPU query encoder, retrieves Qdrant passages, and asks OpenAI for a structured
answer. The existing citation validator checks passage IDs, quotes, source
metadata, and evidence labels before presenting an answer. An unsupported
question should return an insufficient-evidence response. Structural
validation does not prove every statement is semantically correct, so
reviewers should inspect the shown passages.

The deployed Neo4j graph had no approved family claims when this package was
prepared. This demo deliberately uses **Vector RAG fallback**; any graph-like
view of a recorded extraction pilot is labeled as such. It does not claim a
successful live Graph RAG result or fabricate family relationships.

These three questions produced validated live answers with the packaged corpus
and a configured OpenAI model in local tests:

- How did Perseus defeat Medusa in the Library?
- Who helped Perseus kill Medusa?
- What happened to the children of Niobe?

The answers are model outputs and may vary. Check their cited passages each time.

## Troubleshooting and scope

- `api` exits immediately: fill in both required values in `.env`, then run
  `docker compose up -d --build` again. Never paste the key into browser code.
- Qdrant is unhealthy: inspect `docker compose logs qdrant`; ensure Docker
  has enough memory and disk. The index is rebuilt from included vectors.
- Image build fails while extracting a layer with a read-only file system:
  check free host and Docker Desktop disk-image space, then restart Docker
  Desktop and retry `docker compose up -d --build`. The API Dockerfile uses
  CPU-only PyTorch; `libtorch_cuda.so` in a new build points to an old image
  layer or an outdated demo package.
- Model load or query fails: inspect `docker compose logs api`; verify the
  model files against `data/demo/runtime_manifest.json` and allocate more RAM.
- Missing or mismatched artifact: regenerate the package with
  `python scripts/package_demo.py --output /path/to/empty/directory` from the
  original source checkout after `npm run build:live` in `web/`.
- Unsupported question: ask about events described in the included *Library*
  and *Epitome*. The package excludes Theogony and both PDFs for rights reasons.

The model snapshot is Google EmbeddingGemma 2 at commit
`f9972ac22e696a105c482202646979e33e4b5a1e` (Apache 2.0). The two
Perseus XML editions are CC BY-SA 4.0; edition names, upstream URLs, and
attribution are in `data/sources.json` and the application source view.
Retain attribution and applicable ShareAlike terms when redistributing this
package. The linux/arm64 containers were built and tested under Docker
Desktop on macOS arm64, including a live OpenAI answer with validated
citations. A native Linux host and linux/amd64 remain untested.
