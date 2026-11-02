"""Public hybrid response assembly and referential validation."""

import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from mythosgraph.hybrid.answer_generation import build_generation_input, validate_answer
from mythosgraph.hybrid.conflict_presentation import present_conflicts

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3] / "schemas/hybrid_response.schema.json"
)


def build_response(question, fused, generated):
    if fused["question"] != question or generated["question"] != question:
        raise ValueError("Response inputs belong to different questions")
    _, labels, paths = build_generation_input(question, fused)
    digest = hashlib.sha256(fused["rendered_context"].encode("utf-8")).hexdigest()
    if generated.get("context_sha256") != digest:
        raise ValueError("Generation record belongs to another evidence context")
    if generated.get("valid") is True:
        errors = validate_answer(
            {
                key: generated[key]
                for key in ("statements", "insufficient_evidence", "limitations")
            },
            labels,
            paths,
            fused["incomplete"],
            present_conflicts(fused, labels),
        )
        if errors:
            raise ValueError(
                "Generation record fails evidence validation: " + "; ".join(errors)
            )
    sources, entities, relationships = [], {}, []
    for label, unit in labels.items():
        data = unit["data"]
        if unit["kind"] == "claim":
            for endpoint in ("subject", "object"):
                entity = data[endpoint]
                identity = entity["entity_id"]
                if identity in entities and entities[identity] != entity:
                    raise ValueError("Conflicting entity metadata")
                entities[identity] = entity
            sources.append(
                {
                    "label": label,
                    "kind": "graph",
                    "evidence_id": unit["id"],
                    "data": {
                        "source": data["source"],
                        "passage": data["passage"],
                        "claim": data["claim"],
                    },
                }
            )
            relationships.append(
                {
                    "claim_id": data["claim"]["claim_id"],
                    "subject_id": data["subject"]["entity_id"],
                    "predicate": data["claim"]["predicate"],
                    "object_id": data["object"]["entity_id"],
                    "evidence_label": label,
                }
            )
        else:
            sources.append(
                {
                    "label": label,
                    "kind": "vector",
                    "evidence_id": unit["id"],
                    "data": data,
                }
            )
    used_labels = (
        {
            label
            for statement in generated.get("statements", [])
            for label in statement.get("evidence_labels", [])
        }
        if generated.get("valid") is True
        else set()
    )
    for source in sources:
        source["used_in_answer"] = source["label"] in used_labels
    # Conflict presentation comes from fused reviewed links, never model fields.
    conflicts = present_conflicts(fused, labels)
    valid = generated.get("valid") is True
    answer_text = None
    if valid:
        cited_text = " ".join(
            statement["text"]
            + " "
            + "".join("[" + label + "]" for label in statement["evidence_labels"])
            for statement in generated["statements"]
        )
        answer_text = " ".join([cited_text, *generated["limitations"]]).strip()
    result = {
        "schema_version": "1.0",
        "question": question,
        "Answer": {
            "text": answer_text,
            "status": generated["status"],
            "valid": valid,
            "insufficient_evidence": generated.get("insufficient_evidence", True),
            "statements": generated.get("statements", []) if valid else [],
            "limitations": generated.get("limitations", []),
        },
        "Sources": sources,
        "Entities": list(entities.values()),
        "Relationships": relationships,
        "Conflicts": conflicts,
        "Retrieval": {
            "incomplete": fused["incomplete"],
            "upstream_status": fused["upstream_status"],
            "omitted": fused["omitted"],
            "paths": fused["paths"],
            "conflict_summary": fused.get("conflict_summary", {}),
            "route": fused["route"],
            "entity_linking": fused.get("retrieval_metadata", {})
            .get("graph", {})
            .get("plan", {})
            .get("linking", {}),
        },
        "Generation": {
            key: generated[key]
            for key in (
                "prompt_version",
                "model",
                "model_requested",
                "response_id",
                "usage",
                "input_tokens_counted",
                "token_budget",
                "context_sha256",
                "schema_sha256",
                "validation_errors",
                "semantic_review_required",
            )
            if key in generated
        },
    }
    validate_response(result)
    return result


def validate_response(record):
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(record)
    labels = [s["label"] for s in record["Sources"]]
    if len(set(labels)) != len(labels):
        raise ValueError("Duplicate citation labels")
    for statement in record["Answer"]["statements"]:
        if not set(statement["evidence_labels"]) <= set(labels):
            raise ValueError("Answer has unknown citation labels")
    entity_ids = {e["entity_id"] for e in record["Entities"]}
    if len(entity_ids) != len(record["Entities"]):
        raise ValueError("Duplicate entity IDs")
    if len({r["claim_id"] for r in record["Relationships"]}) != len(
        record["Relationships"]
    ):
        raise ValueError("Duplicate relationship claim IDs")
    claim_ids = {r["claim_id"] for r in record["Relationships"]}
    source_by_label = {source["label"]: source for source in record["Sources"]}
    relations_by_label = {
        relation["evidence_label"]: relation for relation in record["Relationships"]
    }
    for relation in record["Relationships"]:
        if (
            relation["subject_id"] not in entity_ids
            or relation["object_id"] not in entity_ids
            or relation["evidence_label"] not in labels
        ):
            raise ValueError("Relationship reference is missing")
        source = source_by_label[relation["evidence_label"]]
        if (
            source["kind"] != "graph"
            or source["data"]["claim"]["claim_id"] != relation["claim_id"]
            or source["data"]["claim"]["predicate"] != relation["predicate"]
        ):
            raise ValueError("Relationship does not match its cited claim")
    for conflict in record["Conflicts"]:
        for account in conflict["accounts"]:
            if account["label"] not in labels or account["claim_id"] not in claim_ids:
                raise ValueError("Conflict account is missing evidence")
            if (
                relations_by_label.get(account["label"], {}).get("claim_id")
                != account["claim_id"]
            ):
                raise ValueError("Conflict account citation points to another claim")
    evidence_ids = {source["evidence_id"] for source in record["Sources"]}
    for path in record["Retrieval"]["paths"]:
        for support in path["supporting_paths"]:
            if not set(support["evidence_ids"]) <= evidence_ids:
                raise ValueError("Derived path has missing evidence")
    answer = record["Answer"]
    if (answer["status"] == "invalid_output") != (answer["valid"] is False):
        raise ValueError("Answer status and validation flag disagree")
    if (
        answer["status"] == "insufficient_evidence"
        and not answer["insufficient_evidence"]
    ):
        raise ValueError("Insufficient status requires evidence gap flag")
    if answer["status"] == "answered" and (
        not answer["valid"] or not answer["statements"] or not answer["text"]
    ):
        raise ValueError("Answered status requires validated cited statements")
    if not answer["statements"] and not answer["insufficient_evidence"]:
        raise ValueError("Empty answer must report insufficient evidence")
    if not record["Answer"]["valid"] and record["Answer"]["text"] is not None:
        raise ValueError("Invalid model answer must be withheld")
    return record
