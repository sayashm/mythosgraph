import xml.etree.ElementTree as ET
from pathlib import Path

from mythosgraph.ingestion.schema import (
    Document,
    Passage,
    PassageRecord,
    Source,
    validate_passage_records,
)
from mythosgraph.processing.xml_extractor import clean_text, extract_note_texts

NS = {"tei": "http://www.tei-c.org/ns/1.0"}


def _document_for_xml_source(source: Source) -> Document:
    if source.source_type != "xml":
        raise ValueError(f"Expected an XML source, got {source.source_type!r}")

    return Document.from_source(source)


def _append_passage_with_notes(
    passages: list[PassageRecord],
    document: Document,
    element: ET.Element,
    *,
    locator: str,
    reference: str,
    section: str,
) -> None:
    text = clean_text(element)

    if text:
        passage = Passage.create(
            document,
            locator=locator,
            reference=reference,
            section=section,
            text=text,
        )
        passages.append(passage.to_record())

    for note_number, note_text in enumerate(extract_note_texts(element), start=1):
        note_passage = Passage.create(
            document,
            locator=f"{locator}:note:{note_number}",
            reference=f"{reference} note {note_number}",
            section="footnotes",
            text=note_text,
        )
        passages.append(note_passage.to_record())


def ingest_library(xml_path: Path, source: Source) -> list[PassageRecord]:
    root = ET.parse(xml_path).getroot()
    document = _document_for_xml_source(source)
    passages: list[PassageRecord] = []

    for book in root.findall(".//tei:div[@subtype='book']", NS):
        book_num = book.get("n")

        for chapter in book.findall("./tei:div[@subtype='chapter']", NS):
            chapter_num = chapter.get("n")

            for section in chapter.findall("./tei:div[@subtype='section']", NS):
                section_num = section.get("n")
                section_reference = f"{book_num}.{chapter_num}.{section_num}"
                _append_passage_with_notes(
                    passages,
                    document,
                    section,
                    locator=section_reference,
                    reference=f"Library {section_reference}",
                    section=section_reference,
                )

    validate_passage_records(passages, expected_source_id=source.source_id)
    return passages


def ingest_epitome(xml_path: Path, source: Source) -> list[PassageRecord]:
    root = ET.parse(xml_path).getroot()
    document = _document_for_xml_source(source)
    passages: list[PassageRecord] = []

    for chapter in root.findall(".//tei:div[@subtype='chapter']", NS):
        chapter_num = chapter.get("n")

        for section in chapter.findall("./tei:div[@subtype='section']", NS):
            section_num = section.get("n")
            section_reference = f"{chapter_num}.{section_num}"
            _append_passage_with_notes(
                passages,
                document,
                section,
                locator=section_reference,
                reference=f"Epitome {section_reference}",
                section=section_reference,
            )

    validate_passage_records(passages, expected_source_id=source.source_id)
    return passages


def ingest_theogony(xml_path: Path, source: Source) -> list[PassageRecord]:
    root = ET.parse(xml_path).getroot()
    document = _document_for_xml_source(source)
    passages: list[PassageRecord] = []

    for line in root.findall(".//tei:l[@n]", NS):
        line_num = line.get("n")
        _append_passage_with_notes(
            passages,
            document,
            line,
            locator=line_num,
            reference=f"Theogony line {line_num}",
            section=line_num,
        )

    validate_passage_records(passages, expected_source_id=source.source_id)
    return passages
