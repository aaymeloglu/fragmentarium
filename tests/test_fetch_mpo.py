"""Exercise the public Zenodo download offline, including the client header."""

import hashlib
import io
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fetch_mpo


@pytest.fixture
def archive(monkeypatch):
    csv = b"signatur,titel\n512,\n"
    entry = {"key": "mpo.csv", "size": len(csv), "checksum": "md5:" + hashlib.md5(csv).hexdigest()}
    responses = {
        "/api/records/17287665/versions/latest": json.dumps({"id": 123, "files": [entry]}).encode(),
        "/api/records/123/files/mpo.csv/content": csv,
    }
    requests = []

    def open_public(request, timeout):
        assert request.host == "zenodo.org"
        assert "github.com/aaymeloglu/fragmentarium" in request.get_header("User-agent")
        requests.append(request.selector)
        return io.BytesIO(responses[request.selector])

    monkeypatch.setattr(fetch_mpo, "urlopen", open_public)
    return responses, requests


def test_latest_release_reuses_verified_copy(archive, tmp_path):
    responses, requests = archive
    path = fetch_mpo.fetch(tmp_path)
    assert path == tmp_path / "123" / "mpo.csv"
    assert path.read_bytes() == responses[requests[1]]
    assert fetch_mpo.fetch(tmp_path) == path
    assert requests == [*responses, requests[0]]


def test_bad_download_leaves_cache_untouched(archive, tmp_path):
    responses, _ = archive
    path = tmp_path / "123" / "mpo.csv"
    path.parent.mkdir()
    path.write_bytes(b"old")
    key = "/api/records/123/files/mpo.csv/content"
    responses[key] = responses[key].replace(b"512", b"513")
    with pytest.raises(ValueError, match="checksum"):
        fetch_mpo.fetch(tmp_path)
    assert path.read_bytes() == b"old"
