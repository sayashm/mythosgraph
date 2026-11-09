# MythosGraph website

Front-end for MythosGraph (Vite + React + TypeScript, Cytoscape.js), light and dark themes.
The default build is a recorded-only static portfolio. The local Docker build enables
the FastAPI question and corpus explorer views. Both use the same recorded JSON exports.

## Run

```bash
npm --prefix web ci
npm --prefix web run build
npm --prefix web run build:live      # local Docker frontend
npm --prefix web run dev             # http://localhost:5173/mythosgraph-site/
npm --prefix web run dev:live        # local API, http://localhost:5173
```

The recorded pilot pages work from tracked `src/data/*.json` without local
databases. `web/scripts/export_data.py` is only for regenerating those exports
when the original ignored pilot run and corpus are present. For a fresh
checkout and live answers, follow the [complete local run guide](../docs/phase9_local_run.md).
For the static GitHub Pages build and publishing process, see
[the Pages guide](../docs/github_pages.md). Start the local API on
`127.0.0.1:8000` using [the API guide](../docs/phase9_api.md).
Vite proxies `/api` to it in local development. The static build has no API calls;
the Docker build uses a same-origin reverse proxy.
See [the UI guide](../docs/phase9_ui.md) and
[live error-state guide](../docs/phase9_errors.md). The live question view
distinguishes unsupported answers from unavailable search, graph and model
services; browser requests have a two-minute deadline and manual retry.

## Pages

| Route | What it shows |
|---|---|
| `/` | Static mode opens recorded pilot answers. Live mode sends typed questions (`?ask=…`) to the API and shows checked answers, citations, source editions and an interactive [live evidence graph](../docs/phase9_graph.md). Suggested examples (`?q=a07`) replay the 24 recorded pilot questions. |
| `/architecture` | Three-lane pipeline; each stage shows facts and a real artifact for "How did Perseus kill Medusa?" |
| `/graph` | Live, model-free search of the local corpus: question → selected passages → editions, with approved Neo4j claims only when available |
| `/concepts` | Terminology: theory plus how MythosGraph uses it |
| `/results` | Key numbers, answer pilot, browser for all 24 reviewed answers, embedding benchmark, chunking comparison, extraction pilot |
| `/case-study` | Phase 9 case study: problem, hypothesis, design decisions, paired 60-question results, extraction comparison and limitations |
| `/sources` | The six editions, licences, and further reading |
| `/roadmap` | Phases 0–9 and their status |
| `/about` | Author page; edit `src/content/about.ts` |

## Data rules

- `scripts/export_data.py` reads `data/answers/pilot/`, `data/eval/`, `data/chunks/corpus/`,
  `data/sources.json` and `data/entity_registry.json`.
- Passage text is exported only for the Perseus TEI and Gutenberg editions. PDF editions
  (unverified or non-commercial licences) appear by reference only.
- Highlighted "supporting" sentences are chosen by word overlap with the answer text that cites
  the passage; they are an approximation, not stored evidence spans.
- Figures in the recorded pilot answer graph are name mentions spotted in passages,
  not resolved entities. The live `/graph` explorer uses `/api/explore`; family
  links come only from approved Neo4j claims returned by that request.
