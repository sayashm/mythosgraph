import json
from pathlib import Path

from mythosgraph.ingestion.schema import load_source_manifest
from mythosgraph.ingestion.tei_ingestor import ingest_library

project_root = Path(__file__).resolve().parents[1]
source_id = "pseudo_apollodorus_library_frazer_1921_xml"
sources = load_source_manifest(project_root / "data/sources.json")
source = sources[source_id]

input_path = project_root / source.file_path

output_path = project_root / "data/processed/apollodorus_library.json"

passages = ingest_library(input_path, source)

output_path.parent.mkdir(parents=True, exist_ok=True)

output_path.write_text(
    json.dumps(passages, ensure_ascii=False, indent=2),
    encoding="utf-8",
)

print(f"Extracted {len(passages)} passages")
print(f"Saved to {output_path}")
print(json.dumps(passages[:2], ensure_ascii=False, indent=2))
