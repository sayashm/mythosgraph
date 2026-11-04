# Phase 9.2 — live question interface

The existing React showcase now has two explicit answer paths:

- The Ask form sends every typed question to the local Phase 9.1 `/ask` API.
  A live response displays its answer status, cited and selected evidence,
  edition provenance, recognized names, accepted graph entities and claims,
  and reviewed alternative accounts when available.
- The five suggested questions and `?q=<pilot-id>` routes continue to show the
  recorded 24-question pilot, including its manual review labels. These
  records are never presented as the result of a new API call.

Run the API as described in [phase9_api.md](phase9_api.md), then start the site:

```bash
npm --prefix web install
npm --prefix web run dev
```

Vite proxies `/api/*` to `127.0.0.1:8000` in development. A deployed build
expects a same-origin `/api` reverse proxy by default. `VITE_API_BASE_URL` can
point to a different API address at build time, but that API must permit the
site's origin through CORS; the current local API permits only Vite's local
development origins. The interface does not put credentials in the browser.
API errors show a retry control and a path back to the recorded examples.
Phase 9.4 adds distinct [timeout, no-answer and database states](phase9_errors.md).

`Answer.status=insufficient_evidence` is shown as a no-answer state, while a
partially supported answer keeps its limitation. Invalid generated text is
withheld, as required by the API response. The cited `[E#]` labels scroll to
the corresponding source card; exact support quotes are highlighted when the
edition's text can be displayed. The source catalog's `text_shown` flag still
governs public display of passages; PDF editions with unresolved rights show
references and metadata only. A vector text shared by several editions is
shown only when at least one displayed edition permits it.

`Entities` and `Relationships` come only from accepted graph claims. Names
recognized by the question linker appear in a separate area and do not imply
a family relation. Phase 9.3 adds a [live evidence graph](phase9_graph.md) to
the answer view. The site's `/graph` page now searches the same local evidence
without an answer-model call; approved claims appear only when the live graph
returns them.

## Verification

`npm --prefix web run build` and `npm --prefix web run lint` pass. A local
mock API was used in the browser to check a cited answer, no-answer, API error,
and retry states; the recorded pilot route still renders. The mock was not a
semantic evaluation or a paid model run.
