from mythosgraph.ingestion.review import select_review_samples
from mythosgraph.ingestion.schema import Document, Passage, Source


def make_passages() -> list[dict]:
    source = Source(
        source_id="review_source",
        file_path="data/raw/txt/review.txt",
        source_type="txt",
        language="en",
        source_url="https://example.com/source",
        download_url="https://example.com/source.txt",
        download_date="2026-10-31",
        download_date_basis="test_fixture",
        local_file_birth_time="2026-10-31T12:00:00+01:00",
        upstream_revision="test-revision",
        upstream_revision_type="test",
        provenance_verified_at="2026-10-31",
        sha256="0" * 64,
        license_status="test_only",
        redistribution_status="test_only",
    )
    document = Document.from_source(source)
    body = [
        Passage.create(
            document,
            locator=f"body:{number}",
            reference=f"Body {number}",
            section=str(number),
            text=f"Body passage {number}.",
        ).to_record()
        for number in range(1, 6)
    ]
    footnote = Passage.create(
        document,
        locator="note:1",
        reference="Note 1",
        section="footnotes",
        text="First footnote.",
    ).to_record()
    return body + [footnote]


def test_select_review_samples_uses_stable_positions_and_footnote():
    samples = select_review_samples(make_passages())

    assert [sample["label"] for sample in samples] == [
        "first",
        "middle",
        "last",
        "first_footnote",
    ]
    assert [sample["reference"] for sample in samples] == [
        "Body 1",
        "Body 3",
        "Body 5",
        "Note 1",
    ]
    assert all(len(sample["text_sha256"]) == 64 for sample in samples)
