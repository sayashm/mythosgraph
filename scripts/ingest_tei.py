import json
from pathlib import Path

from mythosgraph.ingestion.schema import load_source_manifest
from mythosgraph.ingestion.tei_ingestor import (
    ingest_epitome,
    ingest_library,
    ingest_theogony,
)

ROOT = Path(__file__).resolve().parents[1]

SOURCES = [
    (
        "pseudo_apollodorus_library_frazer_1921_xml",
        "apollodorus_library.json",
        ingest_library,
    ),
    (
        "pseudo_apollodorus_epitome_frazer_1921_xml",
        "apollodorus_epitome.json",
        ingest_epitome,
    ),
    (
        "hesiod_theogony_perseus_xml",
        "hesiod_theogony.json",
        ingest_theogony,
    ),
]


def main() -> None:
    sources = load_source_manifest(ROOT / "data/sources.json")

    for source_id, output_name, ingestor in SOURCES:
        source = sources[source_id]
        input_path = ROOT / source.file_path
        output_path = ROOT / "data/processed" / output_name

        passages = ingestor(input_path, source)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(passages, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        print(f"{output_name}: {len(passages)} passages")


if __name__ == "__main__":
    main()
