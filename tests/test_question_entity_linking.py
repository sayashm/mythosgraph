import json
from pathlib import Path

import pytest

from mythosgraph.extraction.entity_resolution import (
    EntityRegistry,
    load_entity_registry,
)
from mythosgraph.hybrid.entity_linking import link_question

PATH = Path(__file__).resolve().parents[1] / "data/entity_registry.json"
REGISTRY = load_entity_registry(PATH)


def test_aliases_repetition_possessives_and_exact_offsets():
    question = "Are HERCULES and Heracles the same? Who is Cronos's mother?"
    result = link_question(question, REGISTRY)
    assert result.status == "linked"
    assert result.entity_ids == ("entity:heracles", "entity:cronus")
    assert len(result.mentions) == 3
    assert all(question[m.start : m.end] == m.text for m in result.mentions)


def test_contextual_names_are_not_disambiguated_by_question_words():
    result = link_question("Who are Cerberus the hound and Earth?", REGISTRY)
    assert result.status == "needs_clarification"
    assert result.entity_ids == ()
    assert set(result.mentions[0].candidate_ids) == {
        "entity:cerberus_hound",
        "entity:cerberus_epitome_7_28",
    }
    assert len(result.mentions[1].candidate_ids) == 1
    assert result.mentions[1].entity_id is None


def test_mixed_resolved_and_ambiguous_mentions():
    result = link_question("How are Zeus and Cerberus related?", REGISTRY)
    assert result.entity_ids == ("entity:zeus",)
    assert result.status == "needs_clarification"


def test_word_boundaries_and_unknown_names():
    assert link_question("Zeusian and Herculesville", REGISTRY).status == "no_match"
    assert link_question("Who is Ares?", REGISTRY).entity_ids == ()
    result = link_question("Zeus and Ares", REGISTRY)
    assert result.entity_ids == ("entity:zeus",)
    assert result.coverage == "curated_mentions_only"


def test_nfkc_keeps_original_offsets():
    question = "Who are Ｚｅｕｓ and Hercules?"
    result = link_question(question, REGISTRY)
    assert result.entity_ids == ("entity:zeus", "entity:heracles")
    assert result.mentions[0].text == "Ｚｅｕｓ"
    assert question[result.mentions[0].start : result.mentions[0].end] == "Ｚｅｕｓ"


def test_longest_multiword_alias_wins_and_whitespace_normalizes():
    payload = json.loads(PATH.read_text())
    payload["entities"][0]["automatic_names"].append("Great Zeus")
    result = link_question(
        "Tell me about Great  Zeus and Hera.", EntityRegistry(payload)
    )
    assert [m.text for m in result.mentions] == ["Great  Zeus", "Hera"]
    assert result.entity_ids == ("entity:zeus", "entity:hera")


@pytest.mark.parametrize("question", ["", " ", None, "x" * 4001])
def test_invalid_input(question):
    with pytest.raises(ValueError):
        link_question(question, REGISTRY)
