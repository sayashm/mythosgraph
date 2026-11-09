from collections import Counter
from pathlib import Path

import pytest

from mythosgraph.evaluation import phase8_review

ROOT = Path(__file__).resolve().parents[1]
LOCAL_CORPUS = ROOT / "data/processed/pdf_cleaning_report.json"


@pytest.mark.skipif(not LOCAL_CORPUS.is_file(), reason="Local corpus is ignored by Git")
def test_draft_covers_frozen_questions_and_all_six_canonical_outputs():
    question_set, draft, passages = phase8_review.load_review_draft(ROOT)
    assert draft["status"] == "draft_unreviewed"
    assert len(draft["canonical_output_sha256"]) == 6
    assert len(question_set["questions"]) == len(draft["records"]) == 60
    assert Counter(record["proposed_answerability"] for record in draft["records"]) == {
        "answerable": 45,
        "unanswerable": 15,
    }
    assert all(
        passage_id in passages
        for record in draft["records"]
        for passage_id in record["evidence_passage_ids"] + record["review_context_ids"]
    )


@pytest.mark.skipif(not LOCAL_CORPUS.is_file(), reason="Local corpus is ignored by Git")
def test_blind_packet_excludes_draft_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(phase8_review, "PACKET_DIR", tmp_path)
    blind_path, candidate_path = phase8_review.render_review_packets(ROOT)
    blind = blind_path.read_text(encoding="utf-8")
    candidate = candidate_path.read_text(encoding="utf-8")

    assert blind.count("## s") == 15
    assert blind.count("## m") == 15
    assert blind.count("## c") == 15
    assert blind.count("## u") == 15
    assert "Draft answer:" not in blind
    assert "Draft answerability:" not in blind
    assert "Draft answer: Rhea." in candidate
    assert "Absence scope:" in candidate
