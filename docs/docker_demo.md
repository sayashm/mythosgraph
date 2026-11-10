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
snapshot, local `.env`, and development directory are excluded from the
reproducible package build. The owner may add a private `.env` after packaging.

Give the reviewer the resulting directory and its `DEMO_README.md`. The API
starts only after it verifies the package and builds the Qdrant index from the
included vectors. The public portfolio is built separately and never calls
this API. For a reviewer without an OpenAI account, the owner can supply a
private `.env` alongside `compose.yaml`. Compose passes it to the API container;
`.dockerignore` excludes it from the image. Anyone who receives that file can
read and use the key, so do not publish the configured package.

On macOS arm64, Docker Desktop built the API image with PyTorch and torchvision
CPU-only wheels. Qdrant, API, and web passed their health checks. The API
indexed 1,278 licensed chunks; a new question returned an answer with two
validated citations that resolved to displayed sources, and an unrelated
question returned `insufficient_evidence`. The first container question took
about 25 seconds. With the model loaded, the API used about 1 GiB of memory
and Qdrant about 150 MiB. The build consumed several GiB of temporary disk
space, so allow at least 12 GiB free before building. linux/amd64 and the
reviewer's machine remain unverified. The finished package was built outside
the macOS synced Documents folder so its files stay stored locally.
