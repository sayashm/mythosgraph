# Static portfolio on GitHub Pages

The source repository is private. The public site is published from the separate
`sayashm/mythosgraph-site` repository at
https://sayashm.github.io/mythosgraph-site/. GitHub Pages on a private
repository requires an eligible paid plan; this arrangement does not expose
the MythosGraph source repository.

`web/` has two build modes. `npm run build` produces the static portfolio with
recorded pilot answers and extracted pilot claims. It has no backend calls.
`npm run build:live` produces the local Docker frontend. Hash routing makes
direct links and refreshes work on Pages. The static Vite base is
`/mythosgraph-site/`.

To update the public site:

```sh
cd web
npm ci
npm run lint
npm run build
cd ..
python3 scripts/export_public_site.py --output /path/to/empty/export
```

Copy the export contents into the public repository, commit, and push `main`.
Its `.github/workflows/pages.yml` uploads `site/` and deploys with `pages: write`
and `id-token: write` only in the deployment job. GitHub Pages must use
**GitHub Actions** as its build source in repository settings.

The public bundle includes approved display snippets from the existing
`web/src/data` export. PDF source text is absent. It identifies recorded
answers and extraction pilot claims as historical data; the graph has no
approved family claims in Neo4j.
