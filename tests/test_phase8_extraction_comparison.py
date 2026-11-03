"""Guard the frozen comparison sample and strict triple matching."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/eval/phase8_extraction_100_v1.json"
sys.path.insert(0, str(ROOT / "scripts"))
from compare_local_cloud_extraction import OUTPUT, summarize, triple_key  # noqa: E402


def test_strict_triple_key_normalizes_symmetric_but_not_parent_direction():
    wife = {"subject": " Hebe ", "predicate": "SPOUSE_OF", "object": "Heracles"}
    husband = {"subject": "HERACLES", "predicate": "SPOUSE_OF", "object": "Hebe"}
    assert triple_key(wife) == triple_key(husband)
    assert triple_key({**wife, "predicate": "PARENT_OF"}) != triple_key(
        {**husband, "predicate": "PARENT_OF"}
    )


def test_frozen_manifest_has_all_pilot_anchors_and_six_source_quotas():
    manifest = json.loads(MANIFEST.read_text())
    passages = manifest["passages"]
    pilot = json.loads((ROOT / "data/eval/extraction_pilot_v1.json").read_text())
    assert len(passages) == len({p["passage_id"] for p in passages}) == 100
    assert {p["passage_id"] for p in passages if p["pilot_anchor"]} == {
        p["passage_id"] for p in pilot["passages"]
    }
    assert sorted(Counter(p["source_id"] for p in passages).values()) == [
        16,
        16,
        17,
        17,
        17,
        17,
    ]


@pytest.mark.skipif(
    not (ROOT / "data/processed/hesiod_theogony.json").exists(),
    reason="Canonical corpus is local and ignored by Git",
)
def test_manifest_verifies_against_audited_corpus():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/phase8_extraction_manifest.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "verified" in result.stdout


@pytest.mark.skipif(
    not (OUTPUT / "cloud").is_dir() or not (OUTPUT / "local").is_dir(),
    reason="Raw model runs are local and ignored by Git",
)
def test_saved_paired_run_hashes_and_pilot_denominators():
    report = summarize()
    local = report["results"]["local"]
    cloud = report["results"]["cloud"]
    assert local["run_sha256"] == (
        "153b6c96d925b40fee85120f94ee41336b7496ea70e2011b06644903d1700a9e"
    )
    assert cloud["run_sha256"] == (
        "a23178e9413e6c40da95af219f31225da18c212fba9307e8ac388e7d6d5e8d6d"
    )
    assert local["passages"] == cloud["passages"] == 100
    assert local["pilot_strict_triples"]["missed_gold"] == 22
    assert cloud["pilot_strict_triples"]["matched"] == 13
