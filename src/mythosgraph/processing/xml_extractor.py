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
