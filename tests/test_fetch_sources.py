"""Local source acquisition must preserve the manifest integrity gate."""

import hashlib
import runpy
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest

sync_source = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts/fetch_sources.py")
)["sync_source"]


def source_for(payload: bytes, *, file_path="data/raw/txt/test.txt"):
    return SimpleNamespace(
        source_id="test_source",
        file_path=file_path,
        download_url="https://example.test/test.txt",
        sha256=hashlib.sha256(payload).hexdigest(),
        upstream_revision_type="internet_archive_file_sha1",
        upstream_revision=hashlib.sha1(payload).hexdigest(),
    )


def test_download_verified_once_and_existing_file_is_reused(tmp_path, monkeypatch):
    payload = b"Pinned source bytes\n"
    calls = []

    def fake_open(request, *, timeout):
        calls.append((request.full_url, timeout))
        return BytesIO(payload)

    monkeypatch.setitem(sync_source.__globals__, "urlopen", fake_open)
    source = source_for(payload)
    assert sync_source(tmp_path, source) == "downloaded and verified"
    assert (tmp_path / source.file_path).read_bytes() == payload
    assert sync_source(tmp_path, source, verify_only=True) == "verified"
    assert calls == [(source.download_url, 60)]


def test_bad_download_is_removed_without_creating_source(tmp_path, monkeypatch):
    source = source_for(b"expected")
    monkeypatch.setitem(
        sync_source.__globals__,
        "urlopen",
        lambda *_args, **_kwargs: BytesIO(b"changed"),
    )
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        sync_source(tmp_path, source)
    assert not (tmp_path / source.file_path).exists()
    assert not list((tmp_path / "data/raw/txt").glob(".download-*"))


def test_manifest_path_cannot_escape_raw_directory(tmp_path):
    source = source_for(b"test", file_path="data/raw/../../other.txt")
    with pytest.raises(ValueError, match="outside data/raw"):
        sync_source(tmp_path, source, verify_only=True)
