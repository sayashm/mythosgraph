"""Idempotent uniqueness constraints with semantic post-verification."""

from dataclasses import dataclass


@dataclass(frozen=True)
class IdentityConstraint:
    name: str
    label: str
    property: str

    @property
    def cypher(self):
        return f"CREATE CONSTRAINT {self.name} IF NOT EXISTS FOR (n:{self.label}) REQUIRE n.{self.property} IS UNIQUE"


IDENTITY_CONSTRAINTS = (
    IdentityConstraint("mythosgraph_entity_id_unique", "Entity", "entity_id"),
    IdentityConstraint("mythosgraph_claim_id_unique", "Claim", "claim_id"),
    IdentityConstraint("mythosgraph_passage_id_unique", "Passage", "passage_id"),
    IdentityConstraint("mythosgraph_source_id_unique", "Source", "source_id"),
)
SHOW_CONSTRAINTS = "SHOW CONSTRAINTS YIELD name, type, entityType, labelsOrTypes, properties RETURN name, type, entityType, labelsOrTypes, properties"


def verify_constraints(rows):
    """Accept equivalent constraints under other names; reject name collisions."""
    rows = list(rows)
    verified = []
    for expected in IDENTITY_CONSTRAINTS:

        def matches(row):
            return (
                row["entityType"] == "NODE"
                and row["type"] in ("UNIQUENESS", "NODE_PROPERTY_UNIQUENESS")
                and row["labelsOrTypes"] == [expected.label]
                and row["properties"] == [expected.property]
            )

        named = [row for row in rows if row["name"] == expected.name]
        if named and not matches(named[0]):
            raise ValueError(f"Constraint name collision: {expected.name}")
        equivalents = [row for row in rows if matches(row)]
        if not equivalents:
            raise ValueError(
                f"Missing uniqueness constraint: {expected.label}.{expected.property}"
            )
        verified.append(equivalents[0]["name"])
    return verified


def ensure_constraints(driver, database="neo4j"):
    """Create only missing constraints; never drop constraints or edit data."""
    with driver.session(database=database) as session:
        existing = [record.data() for record in session.run(SHOW_CONSTRAINTS)]
        for expected in IDENTITY_CONSTRAINTS:
            for row in existing:
                if row["name"] == expected.name and not (
                    row["entityType"] == "NODE"
                    and row["type"] in ("UNIQUENESS", "NODE_PROPERTY_UNIQUENESS")
                    and row["labelsOrTypes"] == [expected.label]
                    and row["properties"] == [expected.property]
                ):
                    raise ValueError(f"Constraint name collision: {expected.name}")
        for constraint in IDENTITY_CONSTRAINTS:
            session.run(constraint.cypher).consume()
        return verify_constraints(
            record.data() for record in session.run(SHOW_CONSTRAINTS)
        )
