"""Deterministic, citation-preserving context selection with an exact char cap."""

import hashlib
import json
from collections import deque

from mythosgraph.hybrid.routing import classify_question

FUSION_VERSION = "1.1"


def render_context(units, paths, conflicts=None):
    payload = {"evidence": units, "paths": paths}
    if conflicts is not None:
        payload["conflicts"] = conflicts
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def fuse_context(
    question, graph_result=None, vector_result=None, *, max_chars=12000, max_items=12
):
    route = classify_question(question)
    if type(max_chars) is not int or not 128 <= max_chars <= 100000:
        raise ValueError("max_chars must be 128–100000")
    if type(max_items) is not int or not 1 <= max_items <= 50:
        raise ValueError("max_items must be 1–50")
    for result in (graph_result, vector_result):
        if result is not None and result.get("question") != question:
            raise ValueError("Retrieval result belongs to another question")
    groups = {"graph": deque(), "vector": deque()}
    known_claims = {}
    duplicates = 0
    path_keys = set()

    def claim_unit(row):
        nonlocal duplicates
        claim_id = row["claim"]["claim_id"]
        if not isinstance(claim_id, str) or not claim_id:
            raise ValueError("Graph evidence requires claim IDs")
        for key in ("subject", "object", "passage", "source"):
            if not isinstance(row.get(key), dict):
                raise ValueError("Incomplete graph evidence row")
        unit = {"id": "G:" + claim_id, "kind": "claim", "data": row}
        if claim_id in known_claims:
            if known_claims[claim_id] != unit:
                raise ValueError("Same claim ID has conflicting evidence")
            duplicates += 1
        known_claims[claim_id] = unit
        return unit

    if graph_result is not None and graph_result.get("status") == "evidence":
        evidence = graph_result.get("evidence", [])
        if len(evidence) > 100:
            raise ValueError("Graph evidence exceeds retrieval bounds")
        for item in evidence:
            if "claim" in item:
                groups["graph"].append(([claim_unit(item)], None))
            else:
                paths = (
                    [item["left_path"], item["right_path"]]
                    if "left_path" in item
                    else [item]
                )
                units, descriptors = {}, []
                for path in paths:
                    if (
                        not 1 <= len(path["steps"]) <= 6
                        or len(path["entity_ids"]) != len(path["steps"]) + 1
                    ):
                        raise ValueError("Invalid ancestry evidence path")
                    refs = []
                    if path["ancestor_id"] != path["entity_ids"][-1] or len(
                        set(path["entity_ids"])
                    ) != len(path["entity_ids"]):
                        raise ValueError("Invalid ancestry endpoints or cycle")
                    for index, row in enumerate(path["steps"]):
                        if (
                            row["claim"].get("predicate") != "PARENT_OF"
                            or row["object"].get("entity_id")
                            != path["entity_ids"][index]
                            or row["subject"].get("entity_id")
                            != path["entity_ids"][index + 1]
                        ):
                            raise ValueError("Ancestry steps do not match entity path")
                        unit = claim_unit(row)
                        units[unit["id"]] = unit
                        refs.append(unit["id"])
                    descriptors.append(
                        {"entity_ids": path["entity_ids"], "evidence_ids": refs}
                    )
                descriptor = {
                    "derived": True,
                    "ancestor_id": item["ancestor_id"],
                    "supporting_paths": descriptors,
                }
                key = json.dumps(descriptor, sort_keys=True)
                if key in path_keys:
                    duplicates += 1
                    continue
                path_keys.add(key)
                groups["graph"].append((list(units.values()), descriptor))
    conflict_count = 0
    incompatible_pairs = []
    if graph_result is not None and graph_result.get("status") == "evidence":
        links = graph_result.get("conflicts", [])
        if len(links) > 100:
            raise ValueError("Conflict evidence exceeds retrieval bounds")
        seen_links = set()
        for link in reversed(links):
            if link["kind"] not in ("CONTRADICTS", "ALTERNATIVE_ACCOUNT"):
                raise ValueError("Unsupported reviewed conflict kind")
            left, right = claim_unit(link["left"]), claim_unit(link["right"])
            if left["id"] == right["id"]:
                raise ValueError("Conflict cannot refer to the same claim")
            incompatible_pairs.append({left["id"], right["id"]})
            if link["link_id"] in seen_links:
                continue
            seen_links.add(link["link_id"])
            if not all(
                isinstance(link["review"].get(key), str) and link["review"][key].strip()
                for key in ("reviewer_id", "reviewed_at", "rationale")
            ):
                raise ValueError("Conflict review metadata is missing")
            descriptor = {
                "reviewed_conflict": True,
                "link_id": link["link_id"],
                "kind": link["kind"],
                "left_evidence_id": left["id"],
                "right_evidence_id": right["id"],
                "review": link["review"],
            }
            groups["graph"].appendleft(([left, right], descriptor))
        conflict_count = len(seen_links)
    vectors = {}
    if vector_result is not None and vector_result.get("status") == "evidence":
        hits = vector_result.get("results", [])
        if len(hits) > 100:
            raise ValueError("Vector evidence exceeds retrieval bounds")
        for hit in hits:
            text = hit["text"]
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest != hit["text_sha256"] or not isinstance(
                hit.get("citation"), dict
            ):
                raise ValueError("Invalid vector text or citation")
            origin = {
                "chunk_id": hit["chunk_id"],
                "rank": hit["rank"],
                "score": hit["score"],
                "citation": hit["citation"],
            }
            if digest in vectors:
                duplicates += 1
                if origin not in vectors[digest]["data"]["origins"]:
                    vectors[digest]["data"]["origins"].append(origin)
            else:
                vectors[digest] = {
                    "id": "V:" + digest,
                    "kind": "passage_text",
                    "data": {"text": text, "text_sha256": digest, "origins": [origin]},
                }
        for unit in sorted(
            vectors.values(),
            key=lambda u: (min(o["rank"] for o in u["data"]["origins"]), u["id"]),
        ):
            groups["vector"].append(([unit], None))
    selected, paths, omitted, selected_conflicts = {}, [], [], []
    order = (
        ("vector", "graph") if route.category == "narrative" else ("graph", "vector")
    )
    while any(groups.values()):
        for channel in order:
            if not groups[channel]:
                continue
            units, path = groups[channel].popleft()
            if (
                path is not None
                and path.get("derived")
                and any(pair <= {u["id"] for u in units} for pair in incompatible_pairs)
            ):
                omitted.append(
                    {
                        "channel": channel,
                        "evidence_ids": [u["id"] for u in units],
                        "reason": "incompatible_account_path",
                    }
                )
                continue
            proposed = {**selected, **{u["id"]: u for u in units}}
            is_conflict = path is not None and path.get("reviewed_conflict", False)
            proposed_paths = paths + (
                [path] if path is not None and not is_conflict else []
            )
            proposed_conflicts = selected_conflicts + ([path] if is_conflict else [])
            text = render_context(
                list(proposed.values()), proposed_paths, proposed_conflicts
            )
            if len(proposed) > max_items or len(text) > max_chars:
                omitted.append(
                    {
                        "channel": channel,
                        "evidence_ids": [u["id"] for u in units],
                        "reason": "context_budget",
                    }
                )
                continue
            selected, paths, selected_conflicts = (
                proposed,
                proposed_paths,
                proposed_conflicts,
            )
    units = list(selected.values())
    rendered = render_context(units, paths, selected_conflicts)
    upstream = {
        channel: result.get("status") if result is not None else "not_supplied"
        for channel, result in (("graph", graph_result), ("vector", vector_result))
    }
    incomplete = bool(omitted) or any(
        result is not None
        and (
            result.get("truncated", False)
            or result.get("status")
            in (
                "graph_unavailable",
                "vector_unavailable",
                "invalid_evidence",
                "needs_clarification",
            )
        )
        for result in (graph_result, vector_result)
    )
    return {
        "fusion_version": FUSION_VERSION,
        "question": question,
        "route": route.to_record(),
        "status": "evidence" if units else "empty",
        "units": units,
        "paths": paths,
        "conflicts": selected_conflicts,
        "conflict_summary": {
            "scope": "reviewed_links_only",
            "retrieved": conflict_count,
            "included": len(selected_conflicts),
            "retrieval_status": "checked"
            if graph_result is not None and "conflicts" in graph_result
            else "not_checked",
            "truncated": graph_result.get("conflicts_truncated", False)
            if graph_result is not None
            else False,
        },
        "rendered_context": rendered,
        "char_count": len(rendered),
        "max_chars": max_chars,
        "max_items": max_items,
        "duplicates_collapsed": duplicates,
        "omitted": omitted,
        "incomplete": incomplete,
        "upstream_status": upstream,
        "retrieval_metadata": {
            "graph": {
                key: graph_result[key]
                for key in (
                    "plan",
                    "error",
                    "vector_required",
                    "derived",
                    "truncated",
                    "conflict_scope",
                    "conflicts_truncated",
                )
                if graph_result is not None and key in graph_result
            },
            "vector": {
                key: vector_result[key]
                for key in (
                    "provenance",
                    "error",
                    "reason",
                    "top_k",
                    "source_ids",
                    "content_kinds",
                )
                if vector_result is not None and key in vector_result
            },
        },
    }
