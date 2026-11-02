"""Deterministic account-by-account display from budgeted reviewed links."""


def present_conflicts(fused, labels):
    by_id = {unit["id"]: (label, unit) for label, unit in labels.items()}
    results = []
    for link in fused.get("conflicts", []):
        accounts = []
        for key in ("left_evidence_id", "right_evidence_id"):
            label, unit = by_id[link[key]]
            if unit["kind"] != "claim":
                raise ValueError("Reviewed conflicts require claim evidence")
            row = unit["data"]
            accounts.append(
                {
                    "label": label,
                    "claim_id": row["claim"]["claim_id"],
                    "subject": row["subject"],
                    "predicate": row["claim"]["predicate"],
                    "object": row["object"],
                    "evidence": row["claim"],
                    "passage": row["passage"],
                    "source": row["source"],
                }
            )
        results.append(
            {
                "link_id": link["link_id"],
                "kind": link["kind"],
                "review": link["review"],
                "accounts": accounts,
                "resolution": "unresolved_accounts_preserved",
            }
        )
    return results
