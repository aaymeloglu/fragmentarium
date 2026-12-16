"""Fetch the latest public Swedish MPO catalogue into a versioned cache."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

API = "https://zenodo.org/api/records"
# Zenodo recommends identifying the project. Generic clients can get HTTP 403.
USER_AGENT = "Fragmentarium-MPO/1.0 (+https://github.com/aaymeloglu/fragmentarium)"


def get(url):
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=90) as response:
        return response.read()


def fetch(cache):
    record = json.loads(get(f"{API}/17287665/versions/latest"))
    number = int(record["id"])
    entry = next((f for f in record["files"] if f["key"] == "mpo.csv"), None)
    if entry is None:
        raise ValueError(f"Zenodo record {number} has no mpo.csv")

    def verified(data):
        digest = hashlib.md5(data, usedforsecurity=False).hexdigest()
        return len(data) == entry["size"] and f"md5:{digest}" == entry["checksum"]

    path = cache / str(number) / "mpo.csv"
    if path.is_file() and verified(path.read_bytes()):
        return path
    data = get(f"{API}/{number}/files/mpo.csv/content")
    if not verified(data):
        raise ValueError(f"Size or checksum mismatch for Zenodo record {number}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as directory:
        tmp = Path(directory) / path.name
        tmp.write_bytes(data)
        tmp.replace(path)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/fragmentarium/mpo")
    try:
        print(fetch(parser.parse_args().cache))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Could not fetch MPO catalogue: {exc}\n")
