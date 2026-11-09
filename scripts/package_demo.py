"""Build a portable private demo from two explicitly CC BY-SA licensed editions.

Run `npm run build:live` in web/ first. The package excludes all PDFs and
provisional-license sources. Existing document vectors are subset without
re-embedding, and the exact pinned query model snapshot is copied locally.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

import numpy as np

from mythosgraph.demo_runtime import ALLOWED, load_demo_corpus
from mythosgraph.embeddings.store import DEFAULT_CONFIG, load_corpus_embeddings
from mythosgraph.ingestion.validation import sha256_file

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = (
    Path.home()
    / ".cache/huggingface/hub/models--google--embeddinggemma-2/snapshots"
    / DEFAULT_CONFIG.model.revision
)


def copy(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def record(path: Path, root: Path, source_id: str | None = None) -> dict:
    item = {"path": str(path.relative_to(root)), "sha256": sha256_file(path)}
    if source_id:
        item["source_id"] = source_id
    return item


def package(output: Path) -> None:
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory must be empty: {output}")
    if not SNAPSHOT.is_dir() or not (SNAPSHOT / "model.safetensors").is_file():
        raise FileNotFoundError(f"Pinned EmbeddingGemma snapshot missing: {SNAPSHOT}")
    live_html = ROOT / "web/dist/index.html"
    if not live_html.is_file() or "/assets/" not in live_html.read_text():
        raise ValueError("Run `npm run build:live` in web/ first")
    chunks, vectors, original = load_corpus_embeddings(ROOT, DEFAULT_CONFIG)
    if original["config"]["model"]["revision"] != DEFAULT_CONFIG.model.revision:
        raise ValueError("Stored document vectors use another model revision")
    selected = [
        index for index, chunk in enumerate(chunks) if chunk["source_id"] in ALLOWED
    ]
    if not selected:
        raise ValueError("No licensed chunks found")

    for name in ("pyproject.toml", "uv.lock", "README.md"):
        copy(ROOT / name, output / name)
    shutil.copytree(
        ROOT / "src",
        output / "src",
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    shutil.copytree(ROOT / "schemas", output / "schemas", dirs_exist_ok=True)
    shutil.copytree(ROOT / "web/dist", output / "web/dist", dirs_exist_ok=True)
    shutil.copytree(SNAPSHOT, output / "model", dirs_exist_ok=True, symlinks=False)
    copy(ROOT / "scripts/demo_index.py", output / "scripts/demo_index.py")
    for name in ("Dockerfile.api", "start.sh", "nginx.conf"):
        copy(ROOT / "demo" / name, output / "demo" / name)
    copy(ROOT / "demo/requirements.txt", output / "demo/requirements.txt")
    copy(ROOT / "demo/compose.yaml", output / "compose.yaml")
    copy(ROOT / "demo/.dockerignore", output / ".dockerignore")
    copy(ROOT / "demo/.env.example", output / ".env.example")
    copy(ROOT / "demo/README.md", output / "DEMO_README.md")
    copy(ROOT / "data/entity_registry.json", output / "data/entity_registry.json")

    catalog = json.loads((ROOT / "data/sources.json").read_text(encoding="utf-8"))
    catalog["sources"] = [
        source for source in catalog["sources"] if source["source_id"] in ALLOWED
    ]
    if {source["source_id"] for source in catalog["sources"]} != ALLOWED or any(
        source["redistribution_status"] != "cc_by_sa_with_attribution_and_sharealike"
        for source in catalog["sources"]
    ):
        raise ValueError(
            "Demo source licenses are not explicitly approved for redistribution"
        )
    (output / "data").mkdir(parents=True, exist_ok=True)
    (output / "data/sources.json").write_text(
        json.dumps(catalog, indent=2), encoding="utf-8"
    )

    original_manifest = json.loads(
        (ROOT / "data/chunks/chunk_manifest.json").read_text()
    )
    inputs = []
    outputs = []
    for source_id in [
        item["source_id"]
        for item in original_manifest["outputs"]
        if item["source_id"] in ALLOWED
    ]:
        source_input = next(
            item
            for item in original_manifest["inputs"]
            if item["source_id"] == source_id
        )
        source_output = next(
            item
            for item in original_manifest["outputs"]
            if item["source_id"] == source_id
        )
        input_path = output / "data/demo/passages" / f"{source_id}.json"
        output_path = output / "data/demo/chunks" / f"{source_id}.json"
        copy(ROOT / source_input["path"], input_path)
        copy(ROOT / source_output["path"], output_path)
        inputs.append(record(input_path, output, source_id))
        outputs.append(record(output_path, output, source_id))
    vectors_path = output / "data/demo/vectors.npy"
    vectors_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(vectors_path, vectors[selected])
    model_files = [
        record(file, output)
        for file in sorted((output / "model").rglob("*"))
        if file.is_file()
    ]
    manifest = {
        "version": 1,
        "source_ids": sorted(ALLOWED),
        "passages": inputs,
        "chunks": outputs,
        "vectors": {
            **record(vectors_path, output),
            "dimension": original["dimension"],
            "rows": [
                {
                    "chunk_id": chunks[index]["chunk_id"],
                    "text_sha256": chunks[index]["text_sha256"],
                }
                for index in selected
            ],
        },
        "model": {
            "id": DEFAULT_CONFIG.model.model_id,
            "revision": DEFAULT_CONFIG.model.revision,
            "files": model_files,
        },
        "cache_key": DEFAULT_CONFIG.cache_key(),
    }
    (output / "data/demo/runtime_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    loaded, _, _, _, _ = load_demo_corpus(output, verify_model=True)
    size = sum(file.stat().st_size for file in output.rglob("*") if file.is_file())
    print(f"Ready: {output} | {len(loaded)} licensed chunks | {size / 1024**3:.2f} GiB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    package(parser.parse_args().output.resolve())
