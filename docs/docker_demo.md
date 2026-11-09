# Portable Docker demo build

Build a private reviewer directory from the current source checkout:

```sh
cd web
npm ci
npm run build:live
cd ..
uv run --frozen python scripts/package_demo.py --output /path/to/empty/demo-package
```

The packager checks the six-source chunk and embedding chain, then selects
only the two Pseudo-Apollodorus XML editions with explicit CC BY-SA 4.0
redistribution status. It copies their processed passages and chunks, subsets
the existing vectors in matching order, and copies the pinned EmbeddingGemma
2 model snapshot. It verifies all copied hashes and reports package size.
The original PDF text, provisional-license editions, raw downloads, Neo4j
snapshot, local `.env`, and development directory are excluded.

Give the reviewer the resulting directory and its `DEMO_README.md`. The API
starts only after it verifies the package and builds the Qdrant index from the
included vectors. The public portfolio is built separately and never calls
this API. The reviewer's key stays in their local `.env`, which is excluded
from Docker build context.

On macOS arm64, local (non-container) verification indexed 1,278 chunks and
returned verified citations from CPU retrieval. Three live questions produced
validated answers using the configured OpenAI model; an unrelated question
returned `insufficient_evidence`. The first model load and query took about
21 seconds and peaked near 1 GiB of process memory. Docker Compose syntax
validated, but container startup and linux/amd64 and linux/arm64 execution
remain unverified because the local Docker daemon did not respond, even after
free disk space increased to about 10 GiB. The finished 1.43 GiB package was
also rebuilt outside the macOS synced Documents folder so its files remain
stored locally rather than offloaded by the system.
