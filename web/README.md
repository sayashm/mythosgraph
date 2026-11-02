# MythosGraph website

Front-end showcase for MythosGraph (Vite + React + TypeScript, Cytoscape.js), light and dark themes.
It is static: all data comes from JSON exported from local project runs.

## Run

```bash
python3 web/scripts/export_data.py   # from the repo root: refresh src/data/*.json
npm --prefix web install
npm --prefix web run dev             # http://localhost:5173
```

## Pages

| Route | What it shows |
|---|---|
| `/` | Ask box. A question is matched to the 24 recorded pilot questions (`?q=a07`); the answer view shows the answer with citations, an evidence graph, and the cited passages with supporting sentences highlighted. Unmatched questions (`?ask=…`) explain that live answers need the API |
| `/architecture` | Three-lane pipeline; each stage shows facts and a real artifact for "How did Perseus kill Medusa?" |
| `/graph` | The 22 reviewed family claims as a graph, with multi-hop paths and passage evidence |
| `/concepts` | Terminology: theory plus how MythosGraph uses it |
| `/results` | Key numbers, answer pilot, browser for all 24 reviewed answers, embedding benchmark, chunking comparison, extraction pilot |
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
- Figures in the evidence graph are name mentions spotted in the passages, not resolved
  entities. The family graph uses the hand-written extraction pilot labels, not the Neo4j graph.
