import xml.etree.ElementTree as ET


def extract_text(element: ET.Element) -> str:
    """Extract XML text while excluding editorial notes."""

    parts = [element.text or ""]

    for child in element:
        tag = child.tag.split("}")[-1]

        if tag == "note":
            parts.append(" ")
        else:
            parts.append(extract_text(child))

        parts.append(child.tail or "")

    return "".join(parts)


def clean_text(element: ET.Element) -> str:
    """Extract and normalize whitespace."""

    return " ".join(extract_text(element).split())


def extract_note_texts(element: ET.Element) -> list[str]:
    """Extract non-empty TEI note text in document order."""
    notes: list[str] = []

    for descendant in element.iter():
        tag = descendant.tag.split("}")[-1]

        if tag != "note":
            continue

        text = " ".join("".join(descendant.itertext()).split())

        if not text:
            raise ValueError("TEI note contains no text")

        notes.append(text)

    return notes
