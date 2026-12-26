"""Exercise the MPO workflow without a live catalogue, archive or search service."""
import io
import json
from pathlib import Path
import sys

from PIL import Image
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import mpo_batch as batch
import search


@pytest.fixture
def selection(tmp_path, monkeypatch):
    plan = {"draw": [9], "packets": {"ash": [[9, 2, 90], [9, 1, 0]]}}
    base = "https://lbiiif.riksarkivet.se/arkis!R1000009"
    url = base + "/manifest"
    csv = tmp_path / "catalogue.csv"
    csv.write_text(f"signatur,iiif_manifest,titel\n9,{url},A possible identification\n10,,Other\n")
    work = tmp_path / "work"
    responses = work / "responses"
    responses.mkdir(parents=True)
    (responses / "ash.md").write_bytes(
        b"## 1\r\n\r\nLeft column\r\n\r\n    do(mi)nus di-\r\n    xit [gap] terra\r\n\r\n"
        b"## 2\n\n    ante omnia\n")
    manifest = {"id": url, "items": []}
    files = {}
    for i, color in enumerate(("red", "blue"), 1):
        source = f"{base}_{i:05d}/full/max/0/default.jpg"
        body = dict(id=source, width=20, height=30)
        manifest["items"].append({"items": [{"items": [{"body": body}]}]})
        data = io.BytesIO()
        Image.new("RGB", (20, 30), color).save(data, "JPEG")
        files[source] = data.getvalue()
    files[url] = json.dumps(manifest).encode()
    monkeypatch.setattr(batch.fetch_mpo, "get", files.pop)
    batch.fetch(plan, work, csv)
    assert not files
    batch.fetch(plan, work, csv)  # Cached rerun needs no network.
    assert list(batch.load(work / "catalogue.json")) == ["9"]
    assert (work / "sheet-1.jpg").is_file()
    list(batch.prepare(plan, work))
    return plan, work, tmp_path / "audit"


def test_round_trip(selection):
    plan, work, audit = selection
    reader = work / "readers/ash"
    assert sorted(p.name for p in reader.iterdir()) == ["1.png", "2.png"]
    with Image.open(reader / "1.png") as im:
        assert im.size == (30, 20)
        assert im.getpixel((0, 0))[2] > 240
    batch.freeze(plan, work, audit)
    batch.freeze(plan, work, audit)
    assert (audit / "ash.md").read_bytes() == (work / "responses/ash.md").read_bytes()
    meta = batch.load(audit / "ash.json")
    assert [v["bild"] for v in meta["images"]] == [2, 1]
    assert "possible identification" not in str(meta)
    assert batch.queries(plan, audit) == [{"fragment": "MPO9", "passages": [
        {"text": "dominus dixit", "ref": "Bild 2"}, {"text": "terra", "ref": "Bild 2"},
        {"text": "ante omnia", "ref": "Bild 1"}]}]
    (work / "responses/ash.md").write_text("## 1\nchanged\n## 2\nchanged")
    with pytest.raises(ValueError, match="Conflicting"):
        batch.freeze(plan, work, audit)
    (audit / "ash.md").write_text("changed")
    with pytest.raises(ValueError, match="Changed packet"):
        batch.queries(plan, audit)


@pytest.mark.parametrize("name,content", [
    ("readers/ash/1.png", "bad"), ("readers/ash/label.txt", "candidate"),
    ("maps/ash.json", "[]"), ("responses/ash.md", "## 2\nwrong order\n## 1\nx"),
    ("responses/ash.md", "## 1\nx\n## 2\n/home/reader"), ("responses/ash.md", "## 1\nx\n## 2\n"),
])
def test_invalid_packet_writes_nothing(selection, name, content):
    plan, work, audit = selection
    (work / name).write_text(content)
    with pytest.raises(ValueError):
        batch.freeze(plan, work, audit)
    assert not audit.exists()


def test_reject_substitutions(selection):
    plan, work, audit = selection
    (work / "9-1.jpg").write_bytes((work / "9-2.jpg").read_bytes())
    with pytest.raises(ValueError, match="Changed reader image"):
        batch.freeze(plan, work, audit)
    with pytest.raises(ValueError, match="coverage"):
        batch.packets(dict(plan, draw=[9, 10]))
    with pytest.raises(ValueError, match="Repeated view"):
        batch.packets(dict(plan, packets={"a": [[9, 1, 0], [9, 1, 90]]}))
    with pytest.raises(ValueError, match="Wrong photograph"):
        batch.sources(9, {"id": batch.load(work / "9.json")["id"],
                          "items": batch.load(work / "9.json")["items"][::-1]})


def test_tally_checks_ids_and_dispositions(tmp_path):
    plan = {"draw": [3, 7]}
    ledger = {"unresolved": [7, 10], "matches": [{"mpo": 3}, {"mpo": 11}]}
    (tmp_path / "3.json").write_text('{"n":3,"title":"Work"}')
    with pytest.raises(ValueError, match="Findings"):
        batch.tally(plan, ledger, tmp_path)
    (tmp_path / "7.json").write_text('{"n":7,"open":"Insufficient evidence"}')
    assert batch.tally(plan, ledger, tmp_path) == {"records": 2, "matches": 1, "unresolved": [7]}
    (tmp_path / "7.json").write_text('{"n":7,"title":"Work","open":""}')
    with pytest.raises(ValueError, match="ambiguous"):
        batch.tally(plan, ledger, tmp_path)
    (tmp_path / "7.json").write_text('{"n":7,"title":"Work"}')
    with pytest.raises(ValueError, match="disagrees"):
        batch.tally(plan, ledger, tmp_path)


def test_search_cache_and_corpus_output(tmp_path, monkeypatch, capsys):
    calls = []

    def get(url, timeout):
        calls.append(url)
        return io.BytesIO(b'{"query":"test","total":1,"hits":[{"author":"A","work":"W","text":"passage"}]}')

    monkeypatch.setattr(search, "urlopen", get)
    for query, index in [("test", "p"), ("test", "p"), ('"test"', "p"), ("test", "s")]:
        search.show(search.search("cc", query, index, tmp_path), 1)
    assert len(calls) == 3
    assert "A · W\npassage" in capsys.readouterr().out
    monkeypatch.setattr(search, "urlopen", lambda *a, **kw: io.BytesIO(b'{"error":"unavailable"}'))
    with pytest.raises(ValueError, match="unavailable"):
        search.search("gb", "test", cache=tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 3


def test_saved_leads_distinguish_missing_queries_and_incomplete_search(tmp_path, capsys):
    path = tmp_path / "results.json"
    path.write_text('{"complete":false,"queries":[{"fragment":"MPO9","searched_words":5,"hits":[]}]}')
    search.leads(path, ["MPO9"], 1)
    assert "Incomplete" in capsys.readouterr().err
    with pytest.raises(ValueError, match="No query"):
        search.leads(path, ["MPO1"], 1)


def test_separate_archive_number(selection):
    _, work, _ = selection
    manifest = json.loads((work / "9.json").read_text().replace("R1000009", "R1032104"))
    manifest["label"] = {"sv": ["Medeltida pergamentomslag, SE/RA/80001/Nr 28001-29000/28037 (1000-tal-1500-tal)"]}
    row = dict(signatur="28037", iiif_manifest=manifest["id"],
               bildbetrachter="https://sok.riksarkivet.se/bildvisning/R1032104")
    assert len(batch.sources(28037, manifest, row)) == 2
    with pytest.raises(ValueError, match="viewer"):
        batch.sources(28037, manifest, dict(row, bildbetrachter=row["bildbetrachter"][:-1] + "5"))
    with pytest.raises(ValueError, match="label"):
        batch.sources(28037, dict(manifest, label={"sv": ["Nr 1-1000/280370 (1000-tal-1500-tal)"]}), row)
    with pytest.raises(ValueError, match="photograph"):
        batch.sources(28037, dict(manifest, items=batch.load(work / "9.json")["items"]), row)
    with pytest.raises(ValueError, match="label"):
        batch.sources(32104, manifest, dict(row, signatur="32104"))


def test_repeated_archive_number(selection, tmp_path):
    _, work, _ = selection
    csv = tmp_path / "duplicate.csv"
    viewer = "https://sok.riksarkivet.se/bildvisning/R1032104"
    url = "https://lbiiif.riksarkivet.se/arkis!R1032104/manifest"
    csv.write_text(f"signatur,iiif_manifest,bildbetrachter\n28037,{url},{viewer}\n32104,{url},{viewer}\n")
    with pytest.raises(ValueError, match="Repeated archive number"):
        batch.fetch({"draw": [28037, 32104]}, work, csv)
