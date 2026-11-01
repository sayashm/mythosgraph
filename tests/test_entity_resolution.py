import copy
import json
from pathlib import Path

import pytest

from mythosgraph.extraction.entity_resolution import (
    EntityRegistry,
    load_entity_registry,
    normalize_name,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "data/entity_registry.json"


def test_reviewed_spelling_aliases_share_stable_identity() -> None:
    registry = load_entity_registry(REGISTRY_PATH)
    assert registry.resolve("Heracles").entity_id == "entity:heracles"
    assert registry.resolve(" HERCULES ").entity_id == "entity:heracles"
    assert registry.resolve("Cronus").entity_id == registry.resolve("Cronos").entity_id
    assert (
        registry.resolve("Alcmena").entity_id == registry.resolve("Alcmene").entity_id
    )
    assert normalize_name("  Heracles  ") == "heracles"


def test_common_word_names_require_curated_passage_context() -> None:
    registry = load_entity_registry(REGISTRY_PATH)
    assert registry.resolve("Sky").status == "needs_review"
    assert registry.resolve("Earth").status == "needs_review"
    passage_id = "pseudo_apollodorus_library_frazer_1921_xml:1.1.1"
    assert registry.resolve("Sky", passage_id=passage_id).entity_id == "entity:uranus"
    assert registry.resolve("Earth", passage_id=passage_id).entity_id == "entity:gaia"
    assert registry.resolve("Uranus").entity_id == "entity:uranus"
    assert registry.resolve("Gaia").entity_id == "entity:gaia"


def test_cerberus_homonyms_do_not_merge_on_spelling_or_model_type() -> None:
    registry = load_entity_registry(REGISTRY_PATH)
    assert registry.resolve("Cerberus").status == "needs_review"
    assert (
        registry.resolve("Cerberus", type_hint="MythologicalBeing").status
        == "needs_review"
    )
    assert (
        registry.resolve(
            "Cerberus", passage_id="hesiod_theogony_perseus_xml:310"
        ).entity_id
        == "entity:cerberus_hound"
    )
    assert (
        registry.resolve(
            "Cerberus",
            passage_id="pseudo_apollodorus_epitome_frazer_1921_xml:7.28",
        ).entity_id
        == "entity:cerberus_epitome_7_28"
    )


def test_type_conflict_and_unknown_name_stay_unresolved() -> None:
    registry = load_entity_registry(REGISTRY_PATH)
    assert registry.resolve("Heracles", type_hint="Person").status == "needs_review"
    assert registry.resolve("Madeupname").status == "unknown"
    with pytest.raises(ValueError, match="Invalid figure type"):
        registry.resolve("Heracles", type_hint="Place")


def test_registry_rejects_automatic_collision_and_conflicting_context() -> None:
    payload = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    collision = copy.deepcopy(payload)
    collision["entities"][-1]["automatic_names"] = ["Cerberus"]
    collision["entities"][-1]["contextual_names"] = []
    with pytest.raises(ValueError, match="cannot auto-resolve"):
        EntityRegistry(collision)

    conflict = copy.deepcopy(payload)
    conflict["entities"][-1]["contextual_names"][0]["passage_ids"].append(
        "hesiod_theogony_perseus_xml:310"
    )
    with pytest.raises(ValueError, match="conflicting context"):
        EntityRegistry(conflict)
