"""Prepare a public GitHub Pages repository from the recorded-only web build."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def export(output: Path) -> None:
    dist = ROOT / "web/dist"
    if not (dist / "index.html").is_file():
        raise FileNotFoundError("Run `npm ci && npm run build` in web/ first")
    if "/mythosgraph-site/" not in (dist / "index.html").read_text():
        raise ValueError("Expected the static build for /mythosgraph-site/")
    if any(b"/api" in file.read_bytes() for file in dist.rglob("*") if file.is_file()):
        raise ValueError("Static build contains an API endpoint; check the build mode")
    if output.exists() and any(output.iterdir()):
        raise ValueError(f"Output directory must be empty: {output}")
    (output / "site").mkdir(parents=True, exist_ok=True)
    shutil.copytree(dist, output / "site", dirs_exist_ok=True)
    (output / ".github/workflows").mkdir(parents=True)
    shutil.copy2(
        ROOT / "deploy/public-pages.yml", output / ".github/workflows/pages.yml"
    )
    shutil.copy2(ROOT / "deploy/public-site-README.md", output / "README.md")
    size = sum(file.stat().st_size for file in output.rglob("*") if file.is_file())
    print(f"Prepared {output} ({size / 1024 / 1024:.2f} MiB)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    export(parser.parse_args().output.resolve())
