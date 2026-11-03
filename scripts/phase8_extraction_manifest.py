"""Create or verify the frozen 100-passage Task 8.6 comparison set."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from mythosgraph.ingestion.validation import (
    CANONICAL_OUTPUT_FILES,
    audit_ingestion_outputs,
    load_passage_output,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/eval/phase8_extraction_100_v1.json"
PILOT = ROOT / "data/eval/extraction_pilot_v1.json"
QUOTAS = (17, 17, 17, 17, 16, 16)


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_corpus(root: Path = ROOT) -> dict[str, dict]:
    return {
        passage["passage_id"]: passage
        for path in CANONICAL_OUTPUT_FILES.values()
        for passage in load_passage_output(root / path)
    }


def create_manifest(root: Path = ROOT) -> dict:
    audit_ingestion_outputs(root)
    corpus = load_corpus(root)
    pilot = json.loads((root / "data/eval/extraction_pilot_v1.json").read_text())
    anchors = {item["passage_id"] for item in pilot["passages"]}
    chosen = []
    for (source, path), quota in zip(CANONICAL_OUTPUT_FILES.items(), QUOTAS):
        source_anchors = sorted(
            anchors
            & corpus.keys()
            & {pid for pid, passage in corpus.items() if passage["source_id"] == source}
        )
        if len(source_anchors) > quota:
            raise ValueError(f"Too many pilot anchors for {source}")
        eligible = [
            passage
            for passage in corpus.values()
            if passage["source_id"] == source
            and passage["section"] != "footnotes"
            and 120 <= len(passage["text"]) <= 1800
            and passage["passage_id"] not in anchors
        ]
        eligible.sort(
            key=lambda passage: text_hash("task8.6-v1:" + passage["passage_id"])
        )
        ids = source_anchors + [
            p["passage_id"] for p in eligible[: quota - len(source_anchors)]
        ]
        if len(ids) != quota:
            raise ValueError(f"Too few eligible passages for {source}")
        chosen.extend(
            {
                "passage_id": pid,
                "source_id": source,
                "passage_text_sha256": text_hash(corpus[pid]["text"]),
                "pilot_anchor": pid in anchors,
            }
            for pid in ids
        )
    return {
        "version": "1.0",
        "selection": "All ten prelabelled pilot passages, then deterministic SHA-256 rank within each of six sources; exclude footnotes and require 120-1800 characters. Source quotas 17,17,17,17,16,16.",
        "pilot_sha256": sha256_file(root / "data/eval/extraction_pilot_v1.json"),
        "source_output_sha256": {
            source: sha256_file(root / path)
            for source, path in CANONICAL_OUTPUT_FILES.items()
        },
        "passages": chosen,
    }


def verify_manifest(root: Path = ROOT) -> dict:
    actual = json.loads((root / "data/eval/phase8_extraction_100_v1.json").read_text())
    expected = create_manifest(root)
    if actual != expected:
        raise ValueError(
            "Frozen 100-passage manifest does not match audited corpus or selection"
        )
    return actual


if __name__ == "__main__":
    if MANIFEST.exists():
        verify_manifest()
        print("verified", MANIFEST)
    else:
        MANIFEST.write_text(
            json.dumps(create_manifest(), ensure_ascii=False, indent=2) + "\n"
        )
        print("created", MANIFEST)
