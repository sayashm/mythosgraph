"""Verify the restricted, licensed-source portable demo corpus."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from mythosgraph.embeddings.store import DEFAULT_CONFIG
from mythosgraph.generation.citations import load_sources
from mythosgraph.ingestion.validation import load_passage_output, sha256_file

MANIFEST = "data/demo/runtime_manifest.json"
ALLOWED = {
    "pseudo_apollodorus_library_frazer_1921_xml",
    "pseudo_apollodorus_epitome_frazer_1921_xml",
}


def load_demo_corpus(root: Path, *, verify_model: bool = False):
    path = root / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("version") != 1 or set(manifest["source_ids"]) != ALLOWED:
        raise ValueError("Demo corpus source selection is invalid")
    model = manifest["model"]
    if (model["id"], model["revision"], manifest["cache_key"]) != (
        DEFAULT_CONFIG.model.model_id,
        DEFAULT_CONFIG.model.revision,
        DEFAULT_CONFIG.cache_key(),
    ):
        raise ValueError("Demo vectors require another embedding model")

    def checked(entry):
        relative = Path(entry["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Unsafe demo artifact path")
        file = root / relative
        if sha256_file(file) != entry["sha256"]:
            raise ValueError(f"Demo artifact hash mismatch: {relative}")
        return file

    if verify_model:
        for entry in model["files"]:
            checked(entry)
    chunks = []
    passages = {}
    for entry in manifest["passages"]:
        if entry["source_id"] not in ALLOWED:
            raise ValueError("Unlicensed passage in demo")
        for passage in load_passage_output(checked(entry)):
            if passage["source_id"] != entry["source_id"]:
                raise ValueError("Passage source mismatch")
            passages[passage["passage_id"]] = passage
    for entry in manifest["chunks"]:
        if entry["source_id"] not in ALLOWED:
            raise ValueError("Unlicensed chunk in demo")
        for chunk in json.loads(checked(entry).read_text(encoding="utf-8")):
            if chunk["source_id"] != entry["source_id"]:
                raise ValueError("Chunk source mismatch")
            if (
                hashlib.sha256(chunk["text"].encode("utf-8")).hexdigest()
                != chunk["text_sha256"]
            ):
                raise ValueError("Chunk text hash mismatch")
            chunks.append(chunk)
    vectors = np.load(checked(manifest["vectors"]))
    if vectors.dtype != np.float32 or vectors.shape != (
        len(chunks),
        manifest["vectors"]["dimension"],
    ):
        raise ValueError("Demo vector matrix shape or type mismatch")
    rows = [
        {"chunk_id": c["chunk_id"], "text_sha256": c["text_sha256"]} for c in chunks
    ]
    if rows != manifest["vectors"]["rows"] or not np.isfinite(vectors).all():
        raise ValueError("Demo vectors do not match the licensed chunks")
    sources = load_sources(root)
    if set(sources) != ALLOWED:
        raise ValueError("Demo source catalog contains unlicensed editions")
    embedding_manifest = {
        "cache_key": manifest["cache_key"],
        "dimension": manifest["vectors"]["dimension"],
        "vectors_sha256": manifest["vectors"]["sha256"],
        "chunk_manifest_sha256": sha256_file(path),
    }
    return chunks, vectors, embedding_manifest, passages, sources
