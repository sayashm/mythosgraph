"""Check draft labels and prepare human review without approving any labels."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from mythosgraph.evaluation.phase8_questions import QUESTION_SET_PATH, load_question_set
from mythosgraph.generation.citations import load_passages
from mythosgraph.processing.chunk_pipeline import chunking_input_paths

DRAFT_PATH = Path("data/eval/phase8_review_draft_v1.json")
PACKET_DIR = Path("data/eval/review_packets")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_review_draft(
    root: Path,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Verify the draft's frozen inputs and passage locators.

    This is structural validation; it cannot establish semantic support or
    prove the absence of an answer from the corpus.
    """
    question_set, _ = load_question_set(root)
    draft = json.loads((root / DRAFT_PATH).read_text(encoding="utf-8"))
    if set(draft) != {
        "draft_version",
        "question_set_sha256",
        "source_manifest_sha256",
        "canonical_output_sha256",
        "status",
        "description",
        "records",
    }:
        raise ValueError("Unexpected review draft fields")
    if draft["draft_version"] != "1.0" or draft["status"] != "draft_unreviewed":
        raise ValueError("Review draft must remain unreviewed version 1.0")
    if draft["question_set_sha256"] != sha256_file(root / QUESTION_SET_PATH):
        raise ValueError("Review draft is bound to another question set")
    if draft["source_manifest_sha256"] != sha256_file(root / "data/sources.json"):
        raise ValueError("Review draft is bound to another source manifest")

    paths = chunking_input_paths(root)
    if set(draft["canonical_output_sha256"]) != set(paths):
        raise ValueError("Review draft does not pin all six canonical outputs")
    for source_id, path in paths.items():
        if draft["canonical_output_sha256"][source_id] != sha256_file(path):
            raise ValueError(f"Canonical output changed: {source_id}")

    passages = load_passages(root, paths)
    records = draft["records"]
    if not isinstance(records, list) or len(records) != len(question_set["questions"]):
        raise ValueError("Review draft must cover every question")
    for question, record in zip(question_set["questions"], records, strict=True):
        if (
            not isinstance(record, dict)
            or record.get("question_id") != question["question_id"]
        ):
            raise ValueError("Review draft question IDs or order changed")
        common = {
            "question_id",
            "proposed_answerability",
            "proposed_answer",
            "evidence_passage_ids",
            "review_context_ids",
            "review_flags",
        }
        is_unanswerable = record["proposed_answerability"] == "unanswerable"
        expected_fields = common | (
            {"absence_scope_source_ids"} if is_unanswerable else set()
        )
        if set(record) != expected_fields:
            raise ValueError(f"Unexpected draft fields: {record['question_id']}")
        if not isinstance(record["review_flags"], list) or not all(
            isinstance(flag, str) and flag.strip() for flag in record["review_flags"]
        ):
            raise ValueError(f"Invalid review flags: {record['question_id']}")
        for key in ("evidence_passage_ids", "review_context_ids"):
            ids = record[key]
            if not isinstance(ids, list) or len(ids) != len(set(ids)):
                raise ValueError(f"Invalid {key}: {record['question_id']}")
            if any(passage_id not in passages for passage_id in ids):
                raise ValueError(f"Unknown passage in {key}: {record['question_id']}")
        if is_unanswerable:
            if record["proposed_answer"] is not None or record["evidence_passage_ids"]:
                raise ValueError(
                    f"Unanswerable draft has answer: {record['question_id']}"
                )
            scope = record["absence_scope_source_ids"]
            if (
                not isinstance(scope, list)
                or not scope
                or len(scope) != len(set(scope))
            ):
                raise ValueError(f"Invalid absence scope: {record['question_id']}")
            if any(source_id not in paths for source_id in scope):
                raise ValueError(f"Unknown absence source: {record['question_id']}")
            if any(
                passages[passage_id]["source_id"] not in scope
                for passage_id in record["review_context_ids"]
            ):
                raise ValueError(
                    f"Review context outside scope: {record['question_id']}"
                )
        elif record["proposed_answerability"] == "answerable":
            if (
                not isinstance(record["proposed_answer"], str)
                or not record["proposed_answer"].strip()
                or not record["evidence_passage_ids"]
                or record["review_context_ids"]
            ):
                raise ValueError(
                    f"Answerable draft missing answer/evidence: {record['question_id']}"
                )
        else:
            raise ValueError(f"Unknown answerability: {record['question_id']}")
    return question_set, draft, passages


def render_review_packets(root: Path) -> tuple[Path, Path]:
    """Write a blind form and a separate candidate/evidence packet locally."""
    question_set, draft, passages = load_review_draft(root)
    output_dir = root / PACKET_DIR
    output_dir.mkdir(parents=True, exist_ok=True)
    blind_path = output_dir / "phase8_blind_review_v1.md"
    candidate_path = output_dir / "phase8_candidate_evidence_v1.md"
    blind = [
        "# Phase 8 blind review form",
        "",
        f"Question set SHA-256: `{draft['question_set_sha256']}`.",
        "",
        "Independently read the corpus and record your answer before opening the candidate packet.",
        "For an unanswerable judgment, check the entire named work or six-source scope.",
        "Record exact passage IDs and quotes, explicit/derived relations, and any ambiguity.",
        "This form is unreviewed until a human signs and dates every decision.",
        "",
        "Reviewer name or ID: ",
        "Review date and time (with timezone): ",
        "",
    ]
    candidate = [
        "# Phase 8 candidate answers and source passages",
        "",
        f"Question set SHA-256: `{draft['question_set_sha256']}`.",
        "",
        "Coding-agent draft only. Compare after completing the blind form.",
        "Passage locators and source text are for review; no answer or absence is approved.",
        "",
    ]
    for question, record in zip(
        question_set["questions"], draft["records"], strict=True
    ):
        qid = question["question_id"]
        blind.extend(
            [
                f"## {qid} — {question['category']}",
                "",
                question["question"],
                "",
                "- Answerability: ",
                "- Answer or reason for abstention: ",
                "- Exact passage IDs and supporting quotes: ",
                "- Explicit/derived relation targets, if any: ",
                "- Ambiguity or exclusion: ",
                "",
            ]
        )
        candidate.extend(
            [
                f"## {qid} — {question['category']}",
                "",
                question["question"],
                "",
                f"Draft answerability: **{record['proposed_answerability']}**",
                f"Draft answer: {record['proposed_answer'] or 'Abstain; absence not verified.'}",
                "",
            ]
        )
        if record["review_flags"]:
            candidate.append("Review flags: " + "; ".join(record["review_flags"]))
            candidate.append("")
        if record["proposed_answerability"] == "unanswerable":
            candidate.append(
                "Absence scope: " + ", ".join(record["absence_scope_source_ids"])
            )
            candidate.append("")
        for passage_id in (
            record["evidence_passage_ids"] or record["review_context_ids"]
        ):
            passage = passages[passage_id]
            candidate.extend(
                [
                    f"### {passage['reference']} — `{passage_id}`",
                    "",
                    f"Source: `{passage['source_id']}`",
                    "",
                    *("> " + line for line in passage["text"].splitlines()),
                    "",
                ]
            )
    blind_path.write_text("\n".join(blind), encoding="utf-8")
    candidate_path.write_text("\n".join(candidate), encoding="utf-8")
    return blind_path, candidate_path
