"""Controlled retrieval of explicitly reviewed account links."""

import hashlib
import json
import re

from mythosgraph.graph.queries import query_transaction

QUERY = """
MATCH (a:Claim)-[r:CONTRADICTS|ALTERNATIVE_ACCOUNT]->(b:Claim)
WHERE (a.claim_id IN $claim_ids OR b.claim_id IN $claim_ids)
  AND a._mythosgraph_managed = true AND b._mythosgraph_managed = true
  AND r._mythosgraph_managed = true
  AND a.review_outcome = 'accepted' AND b.review_outcome = 'accepted'
RETURN a.claim_id AS left_id, b.claim_id AS right_id, type(r) AS kind,
       r.reviewer_id AS reviewer_id, r.reviewed_at AS reviewed_at,
       r.rationale AS rationale
ORDER BY left_id, right_id, kind
LIMIT $fetch_limit
"""


def conflicts_transaction(tx, claim_ids, limit=25):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Conflict limit must be 1–100")
    if len(claim_ids) > 100 or any(
        not isinstance(c, str) or not re.fullmatch(r"claim:[0-9a-f]{64}", c)
        for c in claim_ids
    ):
        raise ValueError("Conflict seeds must be at most 100 claim IDs")
    if not claim_ids:
        return {"conflicts": [], "truncated": False}
    rows = list(
        tx.run(QUERY, claim_ids=list(dict.fromkeys(claim_ids)), fetch_limit=limit + 1)
    )
    cache, conflicts, seen = {}, [], set()
    incomplete = len(rows) > limit
    for row in rows[:limit]:
        if row["kind"] not in ("CONTRADICTS", "ALTERNATIVE_ACCOUNT") or any(
            not isinstance(row[key], str)
            or not re.fullmatch(r"claim:[0-9a-f]{64}", row[key])
            for key in ("left_id", "right_id")
        ):
            incomplete = True
            continue
        left_id, right_id = sorted((row["left_id"], row["right_id"]))
        if left_id == right_id or not all(
            isinstance(row[k], str) and row[k].strip()
            for k in ("reviewer_id", "reviewed_at", "rationale")
        ):
            incomplete = True
            continue
        pair = (left_id, right_id, row["kind"])
        if pair in seen:
            incomplete = True
            continue
        seen.add(pair)
        for claim_id in pair[:2]:
            if claim_id not in cache:
                result = query_transaction(tx, "claim", claim_id, 1)
                cache[claim_id] = (
                    result["results"][0]
                    if len(result["results"]) == 1 and not result["truncated"]
                    else None
                )
        if cache[left_id] is None or cache[right_id] is None:
            incomplete = True
            continue
        identity = hashlib.sha256(json.dumps(pair).encode()).hexdigest()
        conflicts.append(
            {
                "link_id": "account-link:" + identity,
                "kind": row["kind"],
                "left": cache[left_id],
                "right": cache[right_id],
                "review": {
                    k: row[k] for k in ("reviewer_id", "reviewed_at", "rationale")
                },
            }
        )
    return {"conflicts": conflicts, "truncated": incomplete}


def evidence_claim_ids(evidence):
    ids = []
    for item in evidence:
        rows = (
            [item]
            if "claim" in item
            else [
                row
                for path in (
                    [item["left_path"], item["right_path"]]
                    if "left_path" in item
                    else [item]
                )
                for row in path["steps"]
            ]
        )
        ids.extend(row["claim"]["claim_id"] for row in rows)
    unique = list(dict.fromkeys(ids))
    return unique[:100], len(unique) > 100
