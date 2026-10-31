import xml.etree.ElementTree as ET

from mythosgraph.processing.xml_extractor import clean_text


def test_clean_text_removes_editorial_notes():
    xml = ET.fromstring("<l>quick-glancing<note>Editorial comment</note>Aphrodite</l>")

    result = clean_text(xml)

    assert result == "quick-glancing Aphrodite"


def test_clean_text_normalizes_whitespace():
    xml = ET.fromstring("<l>Hebe with\n    the crown of gold</l>")

    result = clean_text(xml)

    assert result == "Hebe with the crown of gold"
