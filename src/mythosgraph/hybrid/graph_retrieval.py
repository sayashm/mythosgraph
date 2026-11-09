"""Conservative question plans executed only through controlled graph queries."""

import re
import unicodedata
from dataclasses import asdict, dataclass

from neo4j import unit_of_work
from neo4j.exceptions import DriverError, Neo4jError

from mythosgraph.graph.conflicts import conflicts_transaction, evidence_claim_ids
from mythosgraph.graph.queries import query_transaction
from mythosgraph.graph.traversal import (
    ancestors_transaction,
    common_ancestors_transaction,
)
from mythosgraph.hybrid.entity_linking import link_question
from mythosgraph.hybrid.routing import classify_question

PLANNER_VERSION = "1.1"
# Full-question grammars prevent silently dropping an unknown second name.
GRAMMARS = (
    (
        "parents",
        r"do (?:different )?sources disagree (?:about|on) (?:the )?(?:parents|parentage) of <E0>",
    ),
    (
        "claims",
        r"(?:show|list) (?:conflicting|alternative) (?:claims|accounts) about <E0>",
    ),
    (
        "parents",
        r"(?:who (?:are|were|is|was)|list|name) (?:the )?parents of <E0>",
    ),
    (
        "children",
        r"(?:who (?:are|were)|list|name) (?:the )?children of <E0>",
    ),
    (
        "siblings",
        r"(?:who (?:are|were)|list|name) (?:the )?siblings of <E0>",
    ),
    (
        "spouses",
        r"(?:who (?:is|was) (?:married to|the spouse of)|list (?:the )?spouses of) <E0>",
    ),
    ("ancestors", r"(?:who (?:are|were)|list|find) (?:the )?ancestors of <E0>"),
    (
        "common_ancestors",
        r"(?:who (?:are|were)|find|list) (?:the )?(?:common|shared) ancestors of <E0> and <E1>",
    ),
)


@dataclass(frozen=True)
class GraphPlan:
    planner_version: str
    status: str
    operation: str | None
    entity_ids: tuple[str, ...]
    depth: int
    limit: int
    reason: str
    route: dict
    linking: dict

    def to_record(self):
        return asdict(self)


def plan_graph_question(question, registry, *, depth=3, limit=25):
    if type(depth) is not int or not 1 <= depth <= 6:
        raise ValueError("Depth must be 1–6")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be 1–100")
    route = classify_question(question)
    linking = link_question(question, registry)
    status, operation, reason = "unsupported", None, "unsupported_question_shape"
    if linking.status == "needs_clarification":
        status, reason = "needs_clarification", "ambiguous_entity_mentions"
    elif not linking.entity_ids:
        status, reason = "no_entity", "no_curated_entity_match"
    elif "graph" not in route.retrieval:
        reason = "narrative_vector_route"
    else:
        text = question
        for index in reversed(range(len(linking.mentions))):
            mention = linking.mentions[index]
            text = text[: mention.start] + f"<E{index}>" + text[mention.end :]
        text = " ".join(unicodedata.normalize("NFKC", text).split()).strip(" ?.!")
        for name, pattern in GRAMMARS:
            if re.fullmatch(pattern, text, re.I):
                required = 2 if name == "common_ancestors" else 1
                if (
                    len(linking.mentions) == required
                    and len(linking.entity_ids) == required
                ):
                    status, operation, reason = (
                        "ready",
                        name,
                        "supported_controlled_template",
                    )
                break
    return GraphPlan(
        PLANNER_VERSION,
        status,
        operation,
        linking.entity_ids,
        depth,
        limit,
        reason,
        route.to_record(),
        linking.to_record(),
    )


@unit_of_work(timeout=10)
def execute_plan_transaction(tx, plan):
    if plan.status != "ready":
        raise ValueError("Graph plan is not executable")
    if plan.operation == "ancestors":
        result = ancestors_transaction(tx, plan.entity_ids[0], plan.depth, plan.limit)
        evidence = result["paths"]
    elif plan.operation == "common_ancestors":
        result = common_ancestors_transaction(
            tx, *plan.entity_ids, plan.depth, plan.limit
        )
        evidence = result["results"]
    elif plan.operation in ("parents", "children", "siblings", "spouses", "claims"):
        result = query_transaction(tx, plan.operation, plan.entity_ids[0], plan.limit)
        evidence = result["results"]
    else:
        raise ValueError("Unsupported graph operation")
    seed_ids, seeds_truncated = evidence_claim_ids(evidence)
    conflicts = conflicts_transaction(tx, seed_ids, plan.limit)
    return {
        "conflicts": conflicts["conflicts"],
        "conflict_scope": "reviewed_links_only",
        "conflicts_truncated": conflicts["truncated"] or seeds_truncated,
        "status": "evidence" if evidence else "empty",
        "evidence": evidence,
        "truncated": result["truncated"] or conflicts["truncated"] or seeds_truncated,
        "derived": result.get("derived", False),
    }


def retrieve_graph(
    question, registry, driver=None, *, depth=3, limit=25, database="neo4j"
):
    plan = plan_graph_question(question, registry, depth=depth, limit=limit)
    record = {
        "question": question,
        "plan": plan.to_record(),
        "status": plan.status,
        "evidence": [],
        "truncated": False,
        "vector_required": True,
    }
    if plan.status != "ready":
        return record
    if driver is None:
        raise ValueError("An executable plan requires a Neo4j driver")
    try:
        with driver.session(database=database) as session:
            record.update(session.execute_read(execute_plan_transaction, plan))
    except (Neo4jError, DriverError):
        record.update(status="graph_unavailable", error="graph_read_failed")
        return record
    record["vector_required"] = (
        record["status"] != "evidence"
        or record["truncated"]
        or plan.route["category"] == "hybrid"
    )
    return record
