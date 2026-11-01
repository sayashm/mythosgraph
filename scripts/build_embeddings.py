"""Task 4.2 batch embedding of the official chunk corpus.

Only chunks whose text is not in the cache are encoded, so a rerun on an
unchanged corpus loads no model:

    HF_HUB_OFFLINE=1 uv run python scripts/build_embeddings.py
"""

import argparse
import time
from pathlib import Path

from mythosgraph.embeddings.store import (
    DEFAULT_CONFIG,
    audit_corpus_embeddings,
    build_corpus_embeddings,
    document_encoder,
    load_sentence_transformer,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--batch-size", type=int, default=8)
    args = parser.parse_args()
    config = DEFAULT_CONFIG
    timing: dict[str, float] = {}

    def encode(texts):
        # Load the model lazily: a fully cached rerun never needs it.
        started = time.perf_counter()
        model = load_sentence_transformer(config, args.device)
        timing["load_seconds"] = round(time.perf_counter() - started, 2)
        started = time.perf_counter()
        vectors = document_encoder(model, config, args.batch_size)(texts)
        timing["encode_seconds"] = round(time.perf_counter() - started, 2)
        return vectors

    run = {"device": args.device, "batch_size": args.batch_size, "timing": timing}
    manifest = build_corpus_embeddings(ROOT, config, encode, run)
    audit_corpus_embeddings(ROOT, config)
    print(
        f"Embedded {manifest['chunk_count']} chunks "
        f"({manifest['unique_texts']} unique texts, "
        f"{manifest['newly_encoded_texts']} newly encoded) with "
        f"{config.model.model_id}@{config.model.revision[:8]}, "
        f"dimension {manifest['dimension']}"
    )
    if timing:
        print(f"Timing: {timing}")
    print(f"Saved {manifest['vectors_path']}")


if __name__ == "__main__":
    main()
