"""Bounded, cycle-free ancestry paths over evidence-backed parent assertions."""

from collections import deque

from neo4j import unit_of_work

from mythosgraph.graph.queries import prepare_query, query_transaction

MAX_DEPTH = 6
MAX_EXPANSIONS = 100
MAX_PATHS = 100


def _validate(entity_id, depth, limit):
    prepare_query("parents", entity_id, limit)
    if type(depth) is not int or not 1 <= depth <= MAX_DEPTH:
        raise ValueError("Depth must be an integer from 1 to 6")


def ancestors_transaction(tx, entity_id, depth=3, limit=25):
    _validate(entity_id, depth, limit)
    queue = deque([(entity_id, [entity_id], [])])
    paths = []
    cache = {}
    incomplete = False
    while queue and len(paths) < limit + 1:
        current, entities, steps = queue.popleft()
        if len(steps) >= depth:
            continue
        if current not in cache:
            if len(cache) >= MAX_EXPANSIONS:
                incomplete = True
                break
            cache[current] = query_transaction(tx, "parents", current, 100)
        result = cache[current]
        incomplete = incomplete or result["truncated"]
        for row in result["results"]:
            parent = row["subject"]["entity_id"]
            if parent in entities:
                continue
            path = {
                "ancestor_id": parent,
                "entity_ids": entities + [parent],
                "steps": steps + [row],
                "depth": len(steps) + 1,
            }
            paths.append(path)
            if len(paths) >= limit + 1:
                incomplete = True
                break
            queue.append((parent, path["entity_ids"], path["steps"]))
    return {
        "entity_id": entity_id,
        "max_depth": depth,
        "paths": paths[:limit],
        "truncated": incomplete or len(paths) > limit,
        "derived": True,
    }


def common_ancestors_transaction(tx, left_id, right_id, depth=3, limit=25):
    _validate(left_id, depth, limit)
    _validate(right_id, depth, limit)
    left = ancestors_transaction(tx, left_id, depth, MAX_PATHS)
    right = ancestors_transaction(tx, right_id, depth, MAX_PATHS)
    right_by_id = {}
    for path in right["paths"]:
        right_by_id.setdefault(path["ancestor_id"], []).append(path)
    results = []
    for path in left["paths"]:
        for other in right_by_id.get(path["ancestor_id"], []):
            results.append(
                {
                    "ancestor_id": path["ancestor_id"],
                    "left_path": path,
                    "right_path": other,
                }
            )
            if len(results) > limit:
                break
        if len(results) > limit:
            break
    return {
        "left_id": left_id,
        "right_id": right_id,
        "max_depth": depth,
        "results": results[:limit],
        "truncated": left["truncated"] or right["truncated"] or len(results) > limit,
        "derived": True,
    }


@unit_of_work(timeout=10)
def _read_ancestors(tx, entity_id, depth, limit):
    return ancestors_transaction(tx, entity_id, depth, limit)


@unit_of_work(timeout=10)
def _read_common(tx, left_id, right_id, depth, limit):
    return common_ancestors_transaction(tx, left_id, right_id, depth, limit)


def ancestors(driver, entity_id, *, depth=3, limit=25, database="neo4j"):
    _validate(entity_id, depth, limit)
    with driver.session(database=database) as session:
        return session.execute_read(_read_ancestors, entity_id, depth, limit)


def common_ancestors(driver, left_id, right_id, *, depth=3, limit=25, database="neo4j"):
    _validate(left_id, depth, limit)
    _validate(right_id, depth, limit)
    with driver.session(database=database) as session:
        return session.execute_read(_read_common, left_id, right_id, depth, limit)
