import pytest

from mythosgraph.graph.constraints import IDENTITY_CONSTRAINTS, verify_constraints


def rows():
    return [
        {
            "name": c.name,
            "type": "UNIQUENESS",
            "entityType": "NODE",
            "labelsOrTypes": [c.label],
            "properties": [c.property],
        }
        for c in IDENTITY_CONSTRAINTS
    ]


def test_equivalent_name_is_supported():
    values = rows()
    values[0]["name"] = "existing_entity_constraint"
    assert verify_constraints(values)[0] == "existing_entity_constraint"


def test_collision_and_missing_constraint_fail():
    values = rows()
    values[0]["properties"] = ["wrong_id"]
    with pytest.raises(ValueError, match="collision"):
        verify_constraints(values)
    with pytest.raises(ValueError, match="Missing"):
        verify_constraints(rows()[1:])
