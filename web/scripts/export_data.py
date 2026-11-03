"""Export MythosGraph project data into static JSON for the showcase website.

Reads the local pilot run, its manual review, the chunk corpus, the source
manifest, the entity registry and the extraction pilot gold labels, and writes
small JSON files into ``web/src/data``. Standard library only.

Usage (from the repository root):

    python3 web/scripts/export_data.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "web" / "src" / "data"
PILOT_RUN = ROOT / "data" / "answers" / "pilot" / "pilot_20261101T112631Z.jsonl"

# Passage text is shown only for sources whose licence allows public display
# with attribution. PDF sources are unverified or non-commercial, so the site
# shows their reference and metadata but never their text.
TEXT_ALLOWED = {
    "hesiod_evelyn_white_1914",
    "hesiod_theogony_perseus_xml",
    "pseudo_apollodorus_library_frazer_1921_xml",
    "pseudo_apollodorus_epitome_frazer_1921_xml",
}

# Figures spotted by exact name in retrieved passages for the evidence graph.
# These are surface mentions, not resolved entities; only names in the curated
# registry map to an entity ID.
SPOTTED_NAMES = {
    "Chaos": "MythologicalBeing",
    "Tartarus": "MythologicalBeing",
    "Eros": "Deity",
    "Erebus": "MythologicalBeing",
    "Night": "MythologicalBeing",
    "Aphrodite": "Deity",
    "Metis": "Titan",
    "Typhoeus": "MythologicalBeing",
    "Typhon": "MythologicalBeing",
    "Cottus": "MythologicalBeing",
    "Briareus": "MythologicalBeing",
    "Gyes": "MythologicalBeing",
    "Medusa": "MythologicalBeing",
    "Gorgons": "MythologicalBeing",
    "Hermes": "Deity",
    "Iolaus": "Hero",
    "Hydra": "MythologicalBeing",
    "Deianira": "Person",
    "Nessus": "MythologicalBeing",
    "Cadmus": "Hero",
    "Actaeon": "Hero",
    "Jason": "Hero",
    "Medea": "Person",
    "Aeetes": "Person",
    "Theseus": "Hero",
    "Ariadne": "Person",
    "Minotaur": "MythologicalBeing",
    "Daedalus": "Person",
    "Odysseus": "Hero",
    "Polyphemus": "MythologicalBeing",
    "Cyclops": "MythologicalBeing",
    "Agamemnon": "Hero",
    "Aegisthus": "Person",
    "Clytaemnestra": "Person",
    "Achilles": "Hero",
    "Priam": "Person",
    "Hector": "Hero",
    "Aegeus": "Person",
    "Echidna": "MythologicalBeing",
    "Chimera": "MythologicalBeing",
    "Deucalion": "Person",
    "Pyrrha": "Person",
    "Prometheus": "Titan",
    "Ajax": "Hero",
    "Eurystheus": "Person",
    "Athene": "Deity",
    "Dionysus": "Deity",
    "Ares": "Deity",
    "Demeter": "Deity",
    "Hades": "Deity",
    "Pluto": "Deity",
    "Hestia": "Deity",
    "Earth": "Deity",
    "Heaven": "Deity",
    "Sky": "Deity",
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_chunks() -> dict[str, dict]:
    chunks: dict[str, dict] = {}
    for path in sorted((ROOT / "data" / "chunks" / "corpus").glob("*.json")):
        for chunk in load_json(path):
            chunks[chunk["chunk_id"]] = chunk
    return chunks


def name_index(registry: dict) -> dict[str, tuple[str, str, str | None]]:
    """Map a surface name to (canonical name, type, entity_id or None)."""
    index: dict[str, tuple[str, str, str | None]] = {}
    for name, kind in SPOTTED_NAMES.items():
        index[name] = (name, kind, None)
    # Aliases that the registry resolves only in context are still shown under
    # their canonical name, because the graph is a reading aid, not the store.
    index["Athene"] = ("Athena", "Deity", "entity:athena")
    index["Earth"] = ("Gaia", "Deity", "entity:gaia")
    index["Heaven"] = ("Uranus", "Deity", "entity:uranus")
    index["Sky"] = ("Uranus", "Deity", "entity:uranus")
    index["Typhon"] = ("Typhoeus", "MythologicalBeing", None)
    index["Pluto"] = ("Hades", "Deity", None)
    for entity in registry["entities"]:
        if entity["entity_id"].startswith("entity:cerberus"):
            continue
        for name in entity["automatic_names"]:
            index[name] = (
                entity["canonical_name"],
                entity["entity_type"],
                entity["entity_id"],
            )
    index["Cerberus"] = ("Cerberus", "MythologicalBeing", None)
    return index


def spot(text: str, index: dict) -> list[dict]:
    found: dict[str, dict] = {}
    for name, (canonical, kind, entity_id) in index.items():
        hits = len(re.findall(rf"\b{re.escape(name)}\b", text))
        if not hits:
            continue
        entry = found.setdefault(
            canonical,
            {"name": canonical, "type": kind, "entity_id": entity_id, "count": 0},
        )
        entry["count"] += hits
    return sorted(found.values(), key=lambda e: -e["count"])


def export_questions(chunks: dict, index: dict, sources: dict) -> list[dict]:
    questions = {
        q["question"]: q
        for q in load_json(ROOT / "data/eval/pilot_questions.json")["questions"]
    }
    reviews = {
        r["question"]: r
        for r in load_json(ROOT / "data/eval/pilot_review.json")["reviews"]
    }
    out = []
    for line in PILOT_RUN.read_text(encoding="utf-8").splitlines():
        run = json.loads(line)
        q = questions[run["question"]]
        review = reviews[run["question"]]
        cited = {c["label"] for c in run["used_chunks"]}
        context = []
        for item in run["context"]:
            chunk = chunks.get(item["chunk_id"])
            allowed = item["source_id"] in TEXT_ALLOWED
            text = chunk["text"] if chunk else ""
            context.append(
                {
                    "label": item["label"],
                    "chunk_id": item["chunk_id"],
                    "source_id": item["source_id"],
                    "work": sources[item["source_id"]]["work"],
                    "references": item["references"],
                    "score": round(item["score"], 4),
                    "cited": item["label"] in cited,
                    "text": text if allowed else None,
                    "word_count": chunk["word_count"] if chunk else None,
                    "mentions": spot(text, index)[:8],
                }
            )
        out.append(
            {
                "id": q["question_id"],
                "category": q["category"],
                "work": q["work"],
                "question": q["question"],
                "expected": q["expected"],
                "where": q["where"],
                "answer": run["answer"],
                "insufficient_evidence": run["insufficient_evidence"],
                "verdict": review["verdict"],
                "faithful": review["faithful"],
                "errors": review["errors"],
                "model": run["model"],
                "prompt_version": run["prompt_version"],
                "usage": run["usage"],
                "seconds": run["seconds"],
                "retrieved_candidates": run["retrieved_candidates"],
                "question_mentions": spot(q["question"], index),
                "context": context,
            }
        )
    return out


def export_sources() -> dict[str, dict]:
    works = {
        "hesiod_evelyn_white_1914": "Theogony",
        "hesiod_theogony_perseus_xml": "Theogony",
        "hesiod_theogony_heumann_2021_pdf": "Theogony",
        "pseudo_apollodorus_library_frazer_1921_xml": "Library",
        "pseudo_apollodorus_library_frazer_1921_vol1_pdf": "Library",
        "pseudo_apollodorus_epitome_frazer_1921_xml": "Epitome",
    }
    out = {}
    for s in load_json(ROOT / "data/sources.json")["sources"]:
        out[s["source_id"]] = {
            "source_id": s["source_id"],
            "work": works[s["source_id"]],
            "title": s["title"],
            "author": s["author"],
            "translator": s.get("translator"),
            "year": s["year"],
            "format": s["format"],
            "language": s["language"],
            "source_url": s["source_url"],
            "license": s.get("license"),
            "license_status": s["license_status"],
            "redistribution_status": s["redistribution_status"],
            "text_shown": s["source_id"] in TEXT_ALLOWED,
        }
    return out


def load_passage_texts(passage_ids: set[str]) -> dict[str, str]:
    texts: dict[str, str] = {}
    for path in (ROOT / "data" / "processed").glob("*.json"):
        data = load_json(path)
        if not isinstance(data, list):
            continue
        for p in data:
            if isinstance(p, dict) and p.get("passage_id") in passage_ids:
                texts[p["passage_id"]] = p["text"]
    return texts


def export_claims(registry: dict) -> list[dict]:
    canonical = {"Hercules": "Heracles", "Sky": "Uranus", "Earth": "Gaia"}
    types = {e["canonical_name"]: e["entity_type"] for e in registry["entities"]}
    pilot = load_json(ROOT / "data/eval/extraction_pilot_v1.json")["passages"]
    texts = load_passage_texts({p["passage_id"] for p in pilot})
    claims = []
    for passage in pilot:
        for c in passage["expected_claims"]:
            subject = canonical.get(c["subject"], c["subject"])
            obj = canonical.get(c["object"], c["object"])
            claims.append(
                {
                    "subject": subject,
                    "subject_surface": c["subject"],
                    "subject_type": types.get(
                        subject, SPOTTED_NAMES.get(subject, "Person")
                    ),
                    "predicate": c["predicate"],
                    "object": obj,
                    "object_surface": c["object"],
                    "object_type": types.get(obj, SPOTTED_NAMES.get(obj, "Person")),
                    "passage_id": passage["passage_id"],
                    "reference": passage["reference"],
                    "source_id": passage["passage_id"].split(":")[0],
                    "passage_text": texts.get(passage["passage_id"]),
                }
            )
    return claims


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    registry = load_json(ROOT / "data/entity_registry.json")
    chunks = load_chunks()
    sources = export_sources()
    index = name_index(registry)
    questions = export_questions(chunks, index, sources)
    claims = export_claims(registry)
    files = {
        "questions.json": questions,
        "sources.json": list(sources.values()),
        "claims.json": claims,
        "stats.json": {
            "sources": len(sources),
            "chunks": len(chunks),
            "questions": len(questions),
            "correct": sum(q["verdict"] == "correct" for q in questions),
            "registry_entities": len(registry["entities"]),
            "gold_claims": len(claims),
        },
    }
    for name, data in files.items():
        (OUT / name).write_text(
            json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        print(f"wrote {OUT / name}")


if __name__ == "__main__":
    main()
