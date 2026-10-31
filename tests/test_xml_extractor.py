import xml.etree.ElementTree as ET
from pathlib import Path

from mythosgraph.processing.xml_extractor import clean_text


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
