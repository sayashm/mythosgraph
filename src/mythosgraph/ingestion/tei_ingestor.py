import xml.etree.ElementTree as ET
from pathlib import Path

from mythosgraph.ingestion.schema import (
    Document,
    Passage,
    PassageRecord,
    Source,
    validate_passage_records,
)
from mythosgraph.processing.xml_extractor import clean_text

NS = {"tei": "http://www.tei-c.org/ns/1.0"}


def _document_for_xml_source(source: Source) -> Document:
    if source.source_type != "xml":
        raise ValueError(f"Expected an XML source, got {source.source_type!r}")

    return Document.from_source(source)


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
                text = clean_text(section)

                if not text:
                    continue

                reference = f"{book_num}.{chapter_num}.{section_num}"

                passage = Passage.create(
                    document,
                    locator=reference,
                    reference=f"Library {reference}",
                    section=reference,
                    text=text,
                )
                passages.append(passage.to_record())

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
            text = clean_text(section)

            if not text:
                continue

            reference = f"{chapter_num}.{section_num}"

            passage = Passage.create(
                document,
                locator=reference,
                reference=f"Epitome {reference}",
                section=reference,
                text=text,
            )
            passages.append(passage.to_record())

    validate_passage_records(passages, expected_source_id=source.source_id)
    return passages


def ingest_theogony(xml_path: Path, source: Source) -> list[PassageRecord]:
    root = ET.parse(xml_path).getroot()
    document = _document_for_xml_source(source)
    passages: list[PassageRecord] = []

    for line in root.findall(".//tei:l[@n]", NS):
        line_num = line.get("n")
        text = clean_text(line)

        if not text:
            continue

        passage = Passage.create(
            document,
            locator=line_num,
            reference=f"Theogony line {line_num}",
            section=line_num,
            text=text,
        )
        passages.append(passage.to_record())

    validate_passage_records(passages, expected_source_id=source.source_id)
    return passages
