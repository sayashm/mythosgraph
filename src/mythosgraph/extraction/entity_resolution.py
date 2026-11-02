"""Conservative, curated name resolution for the family-claim MVP."""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

REGISTRY_VERSION = "1.0"
FIGURE_TYPES = frozenset({"Deity", "Titan", "Hero", "MythologicalBeing", "Person"})
ENTITY_ID_PATTERN = re.compile(r"^entity:[a-z0-9_]+$")


def normalize_name(name: str) -> str:
    """Normalize presentation only; never guess spelling or strip name parts."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Entity mention must be a non-empty string")
    return " ".join(unicodedata.normalize("NFKC", name).split()).casefold()


@dataclass(frozen=True, slots=True)
class EntityIdentity:
    entity_id: str
    canonical_name: str
    entity_type: str


@dataclass(frozen=True, slots=True)
class Resolution:
    status: Literal["resolved", "needs_review", "unknown"]
    entity_id: str | None
    candidate_ids: tuple[str, ...]
    reason: str


@dataclass(frozen=True, slots=True)
class _NameRule:
    entity_id: str
    automatic: bool
    passage_ids: frozenset[str]


class EntityRegistry:
    """Resolve only reviewed aliases; return uncertainty instead of guessing."""

    def __init__(self, payload: dict[str, Any]):
        if payload.get("registry_version") != REGISTRY_VERSION:
            raise ValueError(f"Entity registry version must be {REGISTRY_VERSION}")
        records = payload.get("entities")
        if not isinstance(records, list) or not records:
            raise ValueError("Entity registry must have a non-empty entities list")

        identities: dict[str, EntityIdentity] = {}
        index: dict[str, list[_NameRule]] = {}
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("Each entity registry record must be an object")
            entity_id = record.get("entity_id")
            canonical_name = record.get("canonical_name")
            entity_type = record.get("entity_type")
            if not isinstance(entity_id, str) or not ENTITY_ID_PATTERN.fullmatch(
                entity_id
            ):
                raise ValueError(f"Invalid entity_id: {entity_id!r}")
            if entity_id in identities:
                raise ValueError(f"Duplicate entity_id: {entity_id}")
            if not isinstance(canonical_name, str) or not canonical_name.strip():
                raise ValueError(f"Missing canonical_name for {entity_id}")
            if not isinstance(entity_type, str) or entity_type not in FIGURE_TYPES:
                raise ValueError(f"Invalid entity_type for {entity_id}: {entity_type}")

            automatic = record.get("automatic_names")
            contextual = record.get("contextual_names")
            if not isinstance(automatic, list) or not isinstance(contextual, list):
                raise ValueError(f"Names must be lists for {entity_id}")
            if not automatic and not contextual:
                raise ValueError(f"Entity has no names: {entity_id}")
            identities[entity_id] = EntityIdentity(
                entity_id, canonical_name, entity_type
            )

            names_seen: set[str] = set()
            for name in automatic:
                key = normalize_name(name)
                if key in names_seen:
                    raise ValueError(f"Duplicate name for {entity_id}: {name}")
                names_seen.add(key)
                index.setdefault(key, []).append(
                    _NameRule(entity_id, True, frozenset())
                )

            for item in contextual:
                if not isinstance(item, dict):
                    raise ValueError(f"Contextual name must be an object: {entity_id}")
                name = item.get("name")
                passage_ids = item.get("passage_ids")
                key = normalize_name(name)
                if key in names_seen:
                    raise ValueError(f"Duplicate name for {entity_id}: {name}")
                if (
                    not isinstance(passage_ids, list)
                    or not passage_ids
                    or any(
                        not isinstance(pid, str) or ":" not in pid
                        for pid in passage_ids
                    )
                    or len(set(passage_ids)) != len(passage_ids)
                ):
                    raise ValueError(f"Invalid passage_ids for {entity_id}: {name}")
                names_seen.add(key)
                index.setdefault(key, []).append(
                    _NameRule(entity_id, False, frozenset(passage_ids))
                )

        for key, rules in index.items():
            if len(rules) > 1 and any(rule.automatic for rule in rules):
                raise ValueError(f"Colliding name cannot auto-resolve: {key}")
            context_owner: dict[str, str] = {}
            for rule in rules:
                for passage_id in rule.passage_ids:
                    previous = context_owner.setdefault(passage_id, rule.entity_id)
                    if previous != rule.entity_id:
                        raise ValueError(
                            f"Name {key!r} has conflicting context {passage_id}"
                        )

        self.identities = identities
        self._index = index

    def mention_names(self) -> tuple[str, ...]:
        """Expose normalized curated spellings without private resolution rules."""
        return tuple(sorted(self._index))

    def resolve(
        self,
        name: str,
        *,
        passage_id: str | None = None,
        type_hint: str | None = None,
    ) -> Resolution:
        """A model type hint can veto a match but cannot disambiguate a name."""
        key = normalize_name(name)
        if type_hint is not None and type_hint not in FIGURE_TYPES:
            raise ValueError(f"Invalid figure type hint: {type_hint}")
        rules = self._index.get(key, [])
        if not rules:
            return Resolution("unknown", None, (), "name is not in the registry")

        candidates = tuple(sorted({rule.entity_id for rule in rules}))
        eligible = {
            rule.entity_id
            for rule in rules
            if rule.automatic or passage_id in rule.passage_ids
        }
        if len(eligible) != 1:
            return Resolution(
                "needs_review", None, candidates, "name needs curated passage context"
            )

        entity_id = next(iter(eligible))
        if type_hint and self.identities[entity_id].entity_type != type_hint:
            return Resolution(
                "needs_review", None, candidates, "type hint conflicts with registry"
            )
        return Resolution("resolved", entity_id, (entity_id,), "curated name match")


def load_entity_registry(path: Path) -> EntityRegistry:
    return EntityRegistry(json.loads(path.read_text(encoding="utf-8")))
