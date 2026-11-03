"""Fetch the six manifest-pinned source files for local processing only.

Existing files are verified and never overwritten. Downloads are installed
only after their SHA-256 (and recorded Internet Archive SHA-1) match.
"""

import argparse
import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

from mythosgraph.ingestion.schema import Source, load_source_manifest

ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 128 * 1024 * 1024


def destination(root: Path, source: Source) -> Path:
    root = root.resolve()
    raw_root = (root / "data/raw").resolve()
    target = (root / source.file_path).resolve()
    if not raw_root.is_relative_to(root) or not target.is_relative_to(raw_root):
        raise ValueError(f"Source path is outside data/raw: {source.source_id}")
    return target


def verify_file(path: Path, source: Source) -> None:
    sha256 = hashlib.sha256()
    sha1 = hashlib.sha1()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            sha256.update(block)
            sha1.update(block)
    if sha256.hexdigest() != source.sha256:
        raise ValueError(f"SHA-256 mismatch for {source.source_id}: {path}")
    if (
        source.upstream_revision_type == "internet_archive_file_sha1"
        and sha1.hexdigest() != source.upstream_revision
    ):
        raise ValueError(f"Internet Archive SHA-1 mismatch for {source.source_id}")


def sync_source(root: Path, source: Source, *, verify_only: bool = False) -> str:
    target = destination(root, source)
    if target.exists():
        verify_file(target, source)
        return "verified"
    if verify_only:
        raise FileNotFoundError(f"Missing local source: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with NamedTemporaryFile(
            dir=target.parent, prefix=".download-", delete=False
        ) as output:
            temporary = Path(output.name)
            request = Request(
                source.download_url, headers={"User-Agent": "MythosGraph/0.1"}
            )
            with urlopen(request, timeout=60) as response:
                total = 0
                while block := response.read(1024 * 1024):
                    total += len(block)
                    if total > MAX_BYTES:
                        raise ValueError(
                            f"Download exceeds size limit: {source.source_id}"
                        )
                    output.write(block)
        verify_file(temporary, source)
        os.replace(temporary, target)
        return "downloaded and verified"
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="check local files without networking",
    )
    args = parser.parse_args()
    sources = load_source_manifest(ROOT / "data/sources.json")
    for source in sources.values():
        result = sync_source(ROOT, source, verify_only=args.verify_only)
        print(f"{result}: {source.source_id}")
    print(f"Validated {len(sources)} local source files")


if __name__ == "__main__":
    main()
