from dataclasses import replace

import pytest

from mythosgraph.extraction.intermediate_store import (
    ExtractionInputs,
    IntermediateStore,
    build_run_record,
)
from mythosgraph.extraction.quote_pipeline import QuoteModelRun


def test_run_roundtrip_versions_and_tampering(tmp_path):
    inputs = ExtractionInputs(
        "model",
        "2.0",
        *(["a" * 64] * 6),
        "source",
        "b" * 64,
        "source:1",
        "1.0",
        "c" * 64,
    )
    run = QuoteModelRun(
        "2.0",
        "model",
        "model-version",
        "response",
        "incomplete",
        1,
        2,
        "",
        None,
        None,
        ("incomplete",),
    )
    record = build_run_record(
        inputs, run, None, recorded_at_utc="2026-11-01T12:00:00+00:00"
    )
    store = IntermediateStore(tmp_path)
    path = store.save_run(record)
    assert store.save_run(record) == path
    assert store.load_run(path)["inputs"]["model_requested"] == "model"
    assert store.latest_run(inputs) is None
    assert replace(inputs, model_requested="other").input_key != inputs.input_key
    path.write_text("{}")
    with pytest.raises(ValueError, match="digest"):
        store.load_run(path)
