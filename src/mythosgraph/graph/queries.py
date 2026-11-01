"""Allowlisted, bounded queries returning complete source assertion records."""

import re

from neo4j import unit_of_work

BASE = """
MATCH (s:Entity)-[sr:SUBJECT_OF]->(c:Claim)-[ob:OBJECT]->(o:Entity),
      (c)-[ev:SUPPORTED_BY]->(p:Passage)-[fs:FROM_SOURCE]->(src:Source)
WHERE all(n IN [s,c,o,p,src] WHERE n._mythosgraph_managed = true)
  AND all(r IN [sr,ob,ev,fs] WHERE r._mythosgraph_managed = true)
  AND c.review_outcome = 'accepted' AND c.basis = 'explicit'
  AND c.predicate IN ['PARENT_OF','SIBLING_OF','SPOUSE_OF']
  AND c.passage_text_sha256 = p.text_sha256
  AND c.source_sha256 = src.source_sha256
  AND p.source_id = src.source_id
"""
RETURN = """
RETURN DISTINCT properties(s) AS subject, properties(c) AS claim,
       properties(o) AS object, properties(p) AS passage, properties(src) AS source
ORDER BY claim.claim_id
LIMIT $fetch_limit
"""
# All query structure is fixed by the application. User data is parameters only.
TEMPLATES = {
    "parents": BASE
    + " AND c.predicate = 'PARENT_OF' AND o.entity_id = $entity_id "
    + RETURN,
    "children": BASE
    + " AND c.predicate = 'PARENT_OF' AND s.entity_id = $entity_id "
    + RETURN,
    "siblings": BASE
    + " AND c.predicate = 'SIBLING_OF' AND (s.entity_id = $entity_id OR o.entity_id = $entity_id) "
    + RETURN,
    "spouses": BASE
    + " AND c.predicate = 'SPOUSE_OF' AND (s.entity_id = $entity_id OR o.entity_id = $entity_id) "
    + RETURN,
    "claims": BASE
    + " AND (s.entity_id = $entity_id OR o.entity_id = $entity_id) "
    + RETURN,
    "claim": BASE + " AND c.claim_id = $claim_id " + RETURN,
}


def prepare_query(name, identifier, limit=25):
    if name not in TEMPLATES:
        raise ValueError("Unsupported graph query")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be an integer from 1 to 100")
    pattern = r"claim:[0-9a-f]{64}" if name == "claim" else r"entity:[a-z0-9_]+"
    if not isinstance(identifier, str) or not re.fullmatch(pattern, identifier):
        raise ValueError("Invalid stable identifier")
    key = "claim_id" if name == "claim" else "entity_id"
    return TEMPLATES[name], {key: identifier, "fetch_limit": limit + 1}


def query_transaction(tx, name, identifier, limit=25):
    query, parameters = prepare_query(name, identifier, limit)
    rows = [record.data() for record in tx.run(query, **parameters)]
    for row in rows:
        for value in row.values():
            for key in list(value):
                if key.startswith("_mythosgraph_"):
                    value.pop(key)
    return {
        "query": name,
        "identifier": identifier,
        "results": rows[:limit],
        "truncated": len(rows) > limit,
    }


@unit_of_work(timeout=10)
def _read(tx, name, identifier, limit):
    return query_transaction(tx, name, identifier, limit)


def query_graph(driver, name, identifier, *, limit=25, database="neo4j"):
    prepare_query(name, identifier, limit)
    with driver.session(database=database) as session:
        return session.execute_read(_read, name, identifier, limit)
