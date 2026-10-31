import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from mythosgraph.processing.xml_extractor import clean_text, extract_note_texts


def test_clean_text_removes_editorial_notes():
    xml = ET.fromstring("<l>quick-glancing<note>Editorial comment</note>Aphrodite</l>")

    result = clean_text(xml)

    assert result == "quick-glancing Aphrodite"


def test_clean_text_normalizes_whitespace():
    xml = ET.fromstring("<l>Hebe with\n    the crown of gold</l>")

    result = clean_text(xml)

    assert result == "Hebe with the crown of gold"


def test_clean_text_with_theogony_fixture():
    project_root = Path(__file__).resolve().parents[1]

    xml_path = project_root / "tests/fixtures/theogony_sample.xml"

    root = ET.parse(xml_path).getroot()
    result = clean_text(root)

    assert "quick-glancing Aphrodite" in result
    assert "the crown of gold" in result
    assert "coquettishness" not in result


def test_extract_note_texts_preserves_order_and_unicode():
    xml = ET.fromstring(
        """
        <l>
          Body
          <note>First café note.</note>
          <seg>More <note>Second Μνημοσύνη note.</note></seg>
        </l>
        """
    )

    assert extract_note_texts(xml) == [
        "First café note.",
        "Second Μνημοσύνη note.",
    ]


def test_extract_note_texts_rejects_empty_note():
    xml = ET.fromstring("<l>Body<note>   </note></l>")

    with pytest.raises(ValueError, match="TEI note contains no text"):
        extract_note_texts(xml)
