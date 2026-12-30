"""Checks that keep data/fragments.json, the fragment folders and the built site consistent."""
from collections import Counter
import hashlib
import json
from datetime import date
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "data" / "fragments.json").read_text())
MPO = json.loads((ROOT / "data/mpo.json").read_text())

STATUSES = {"identified", "partial", "unidentified"}
CONFIDENCE = {"high", "medium", "low", "none"}
sys.path.insert(0, str(ROOT / "tools"))
from record import KINDS, block_faults  # noqa: E402
REQUIRED = {"id", "institution", "shelfmark", "catalogue_title", "catalogue_date", "status", "confidence",
            "identification", "note", "verify", "record", "manifest", "thumbnail", "order", "examined", "identified_on"}


def test_fields_and_vocabulary():
    for r in DATA:
        assert REQUIRED <= set(r), (r["id"], REQUIRED - set(r))
        assert re.fullmatch(r"F-[a-z0-9]{4}", r["id"]), r["id"]
        assert r["status"] in STATUSES, r["id"]
        assert r["confidence"] in CONFIDENCE, r["id"]
        if r["status"] == "identified":
            assert r.get("kind") in KINDS, (r["id"], "identified rows need a kind")
            assert (r["kind"] == "document") == bool(r.get("document")), r["id"]
            assert date.fromisoformat(r["identified_on"]) <= date.fromisoformat(r["examined"])
            assert r["confidence"] == "high", (r["id"], "identified requires high confidence in a sustained textual match")
        else:
            assert r["identified_on"] is None, r["id"]
            assert "known_from" not in r, (r["id"], "known_from belongs to an identified row")
            assert "kind" not in r, (r["id"], "kind belongs to an identified row")
        if r["status"] == "unidentified":
            assert r["confidence"] == "none", r["id"]
        for k in ("verify", "record", "manifest", "thumbnail"):
            assert r[k].startswith("https://"), (r["id"], k)
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["examined"]), (r["id"], "examined must be YYYY-MM-DD")


def test_site_and_record_agree_on_kinds():
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_site", ROOT / "docs" / "_build_site.py")
    site = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site)
    assert set(site.KINDS) == KINDS


def test_ids_unique_and_ordered():
    ids = [r["id"] for r in DATA]
    assert len(ids) == len(set(ids))
    assert [r["order"] for r in DATA] == sorted(r["order"] for r in DATA)


def test_published_identifications_have_reports():
    records = DATA + MPO["matches"]
    for r in records:
        if r["status"] != "identified":
            continue
        readme = ROOT / "fragments" / r["id"] / "README.md"
        assert readme.exists(), readme
        text = readme.read_text()
        assert r["id"] in text
    for folder in (ROOT / "fragments").iterdir():
        if folder.is_dir():
            assert folder.name in {r["id"] for r in records}, f"{folder.name} has no data row"


def test_no_local_paths_or_secrets():
    bad = re.compile(r"/Users/|AIza[0-9A-Za-z_-]{20,}|\.mcp\.json")
    for p in (list((ROOT / "fragments").rglob("*.md"))
              + list((ROOT / "fragments").glob("*/readings/*.json"))
              + list((ROOT / "prompts").glob("*.md"))
              + [ROOT / "README.md", ROOT / "METHOD.md", ROOT / "CONVENTIONS.md",
                 ROOT / "AGENTS.md", ROOT / "FIRST_READINGS.md", ROOT / "RETRIEVAL.md"]):
        assert not bad.search(p.read_text()), p


def test_site_is_up_to_date():
    """docs/ must equal a fresh build. Builds into a temp copy so the check is the same locally and in CI."""
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "repo"
        shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(".git", ".venv", "__pycache__", ".pytest_cache"))
        subprocess.run([sys.executable, str(work / "docs" / "_build_site.py")], check=True, capture_output=True)
        for p in (work / "docs").glob("*.html"):
            committed = ROOT / "docs" / p.name
            assert committed.exists() and committed.read_text() == p.read_text(), f"docs/{p.name} is stale: run python3 docs/_build_site.py and commit"
    expected = {f"{r['id']}.html" for r in DATA if r['status'] == 'identified' and not r.get('known_from')}
    assert {p.name for p in (ROOT / 'docs').glob('F-*.html')} == expected
    assert not (ROOT / 'docs/review.html').exists()


def test_burndown_page_lists_corpus_and_marks_done():
    import csv
    page = (ROOT / "docs" / "burndown.html").read_text()
    sweeps = sorted((ROOT / "data").glob("unidentified-*.csv"))
    with sweeps[-1].open() as f:
        listed = {r["fragmentarium_id"] for r in csv.DictReader(f) if r.get("scope", "title") in ("title", "generic")}
    listed |= {r["id"] for r in DATA}  # worked records stay listed after the catalogue retitles them
    assert page.count("<tr>") == len(listed) + 1
    for r in DATA:
        link = f'href="{r["id"]}.html"'
        if r['status'] == 'identified' and not r.get('known_from'):
            assert link in page, r['id']
        else:
            assert link not in page, r['id']
            row = next(row for row in page.split('<tr>') if f'>{r["id"]}</a>' in row)
            assert ('Examined; already identified in the literature' if r.get('known_from')
                    else 'Partial' if r['status'] == 'partial' else 'Examined; not identified') in row
    assert 'href="burndown.html"' in (ROOT / "docs" / "index.html").read_text()


def test_tools_parse():
    import ast
    for p in (ROOT / "tools").glob("*.py"):
        ast.parse(p.read_text(), filename=str(p))


def test_fragmentarium_block_on_identified_and_partial_rows():
    """Every identified or partial row carries the fields for the Fragmentarium record."""
    for r in DATA:
        if r["status"] not in ("identified", "partial"):
            continue
        block = r.get("fragmentarium")
        assert block and block.get("content"), (r["id"], "needs a `fragmentarium` block with content")
        assert not block_faults(block), (r["id"], block_faults(block))
        for item in block["content"]:
            assert item.get("title"), (r["id"], "content items need a title")


# Some MPO v1.1 records have separate archive image numbers.
# Keep the catalogue crosswalk independent of the report URLs.
def mpo_archive_id(n):
    separate = {
        20489: "R1032159", 20498: "R1032074", 20501: "R1032075",
        20502: "R1032076", 20503: "R1032077", 21455: "R1032247",
        25359: "R1032237", 25360: "R1032238", 25362: "R1032240",
        25363: "R1032241", 26255: "R1032290", 26256: "R1032291",
        26257: "R1032292", 26258: "R1032293",
        28037: "R1032104", 28038: "R1032105", 28039: "R1032106",
        28040: "R1032107", 28042: "R1032108", 28043: "R1032109",
        30397: "R1032099", 30398: "R1032100", 30399: "R1032101",
        30460: "R1032224", 30702: "R1032154", 30968: "R1032147",
    }
    return separate.get(n, f"R1{n:06d}")


def test_mpo_reports_and_index():
    from html import escape
    index = (ROOT / "docs/index.html").read_text()
    matches = MPO["matches"]
    numbers = {r["mpo"] for r in matches}
    assert len(numbers) == len(matches)
    assert len(set(MPO["unresolved"])) == len(MPO["unresolved"])
    assert numbers.isdisjoint(MPO["unresolved"])
    pilot = [r for r in matches if r["sample"] in {"Initial", "Follow-up"}]
    assert len(pilot) == 14
    assert len({r["fragmentarium"]["title"] for r in pilot}) == 7
    assert sum(r["sample"] == "Initial" for r in matches) == 9
    assert 'href="mpo.html"' not in index
    passages = (ROOT / "docs/passages.html").read_text()
    for is_passage, page in [(False, index), (True, passages)]:
        holdings = Counter(r.get("institution", MPO["institution"]) for r in matches
                           if bool(r.get("passage_of")) == is_passage)
        for name, count in holdings.items():
            assert f'{escape(name)} ({count})</option>' in page
    assert {p.stem for p in (ROOT / "docs").glob("MPO-*.html")} == {r["id"] for r in matches}
    for r in matches:
        page, other = (passages, index) if r.get("passage_of") else (index, passages)
        assert f'href="{r["id"]}.html"' not in other
        table = page.split("<tbody>")[1]
        assert r["id"] == f'MPO-{r["mpo"]}'
        assert not block_faults(r["fragmentarium"]), r["mpo"]
        assert r["fragmentarium"]["content"] and all(item["title"] for item in r["fragmentarium"]["content"])
        assert r["source_links"] and r["cue"]
        assert r["reading"] in {"Image packet before search", "Image packet after a lead", "Source-assisted"}
        if r["reading"] == "Source-assisted":
            assert r["print"] and r["print_location"]
        archive_id = mpo_archive_id(r["mpo"])
        assert r["viewer"].endswith(f'/{archive_id}')
        assert f'{archive_id}_{r["image"]:05d}/' in r["photograph"]
        assert r["kind"] in KINDS
        row, = (tr for tr in table.split("<tr") if f'href="{r["id"]}.html"' in tr)
        assert f'data-id="{r["id"]}"' in row
        assert f'data-holding="{r.get("institution", MPO["institution"])}"' in row
        assert f'data-kind="{r["kind"]}"' in row
        assert f'data-sort="{r["identified_on"]}"' in row
        assert escape(r["thumbnail"]) in row
        report = (ROOT / "docs" / f'{r["id"]}.html').read_text()
        assert escape(r["note"]) in report
        assert "Readings and comparison details" in report
        assert 'href="index.html"' in report and "Proposed catalogue fields" in report
        urls = [MPO["catalogue"], r["viewer"], r["photograph"], *r.get("other_photographs", {}).values()]
        urls.extend(url for _, url in r["source_links"])
        assert all(f'href="{escape(url)}"' in report for url in urls)


def mpo_packet_records(batch):
    records = {}
    for packet in (ROOT / "audits" / batch).glob("*.json"):
        inputs = json.loads(packet.read_text())
        response = packet.with_suffix(".md").read_bytes()
        assert hashlib.sha256(response).hexdigest() == inputs["response_sha256"]
        headings = re.findall(r"^## ([0-9]+)$", response.decode(), re.M)
        assert headings == [str(image["image"]) for image in inputs["images"]]
        for image in inputs["images"]:
            n = image["mpo"]
            key = (n, image["bild"])
            assert key not in records
            assert f'{mpo_archive_id(n)}_{image["bild"]:05d}/' in image["source"]
            records[key] = image["source"]
    return records


@pytest.mark.parametrize("batch, identified, unresolved", [
    ("mpo-casus", {20489, 20498, 20501, 20502, 20503, 20510, 20524}, set()),
    ("mpo-theol16", {21452, 21455, 21468, 21476}, set()),
    ("mpo-mi70", {26255, 26256, 26257, 26258}, set()),
    ("mpo-gr122", {25359, 25360, 25362, 25363}, set()),
    ("mpo-ant66", {20190, 20211}, {20156, 20163, 20219}),
    ("mpo-three-works", {30244, 30245, 30329, 30397, 30398, 30399, 30460,
                         30672, 30673, 30674, 30678, 30702, 30968}, set()),
])
def test_mpo_selected_passages(batch, identified, unresolved):
    packets = mpo_packet_records(batch)
    assert {n for n, _ in packets} == identified | unresolved
    assert unresolved <= set(MPO["unresolved"])
    rows = {r["mpo"]: r for r in MPO["matches"]}
    for n in identified:
        row = rows[n]
        if batch == "mpo-three-works":
            assert row["catalogue"] in row["passage_of"]
            assert "title" not in row["fragmentarium"]
        assert packets[n, row["image"]] == row["photograph"]
        assert row["passages"]["leaf"]["link"] == f'{row["viewer"]}_{row["image"]:05d}'
        assert row["passages"]["source"]["link"] == row["verify"]


def test_ps45_readings_cover_the_published_photographs():
    packets = mpo_packet_records("mpo-ps45")
    rows = {r["mpo"]: r for r in MPO["matches"]}
    expected = {}
    for n in (28037, 28038, 28039, 28040, 28042, 28043):
        row = rows[n]
        photos = {f'Bild {row["image"]}': row["photograph"], **row["other_photographs"]}
        # Bild 1 repeats Bild 2 with a colour target.
        for bild in range(2, 5 if n == 28042 else 6):
            expected[n, bild] = photos[f"Bild {bild}"]
    assert packets == expected


def test_mpo_batch_readings():
    rows = {r["mpo"]: r for r in MPO["matches"]}
    second = mpo_packet_records("mpo-second")
    third = mpo_packet_records("mpo-50")
    previous = {n for n, _ in second}
    current = {n for n, _ in third}
    assert len(previous) == len(second) == 15
    assert previous - rows.keys() == {2995, 5195}
    assert len(rows[2118]["fragmentarium"]["content"]) == 2
    assert len(current) == 50 and len(third) == 52
    assert current.isdisjoint(previous)
    # The initial attempts on Bild 3 of these records yielded no identification.
    for n in (1532, 3603):
        assert "Bild 3" in rows[n]["other_photographs"]
        assert all("Bild 3" not in item["locus"] for item in rows[n]["fragmentarium"]["content"])
    screened = mpo_packet_records("mpo-50b")
    # Four Peter the Chanter leaves already had their identifications in MPO.
    controls = {16, 7601, 8786, 8787}
    assert len(screened) == 54
    assert controls <= {n for n, _ in screened}
    fourth = {key: source for key, source in screened.items() if key[0] not in controls}
    batch = {n for n, _ in fourth}
    assert len(batch) == len(fourth) == 50
    assert batch.isdisjoint(previous | current)
    assert batch.isdisjoint(r["mpo"] for r in MPO["matches"] if r["sample"] in {"Initial", "Follow-up"})
    unresolved = set(MPO["unresolved"])
    assert controls.isdisjoint(rows.keys() | unresolved)
    assert len(batch & rows.keys()) == 42
    assert batch & unresolved == {3598, 7927, 9624, 9654, 9944, 10815, 11251, 11728}
    for images in (second, third, fourth):
        for (n, bild), source in images.items():
            if n not in rows:
                assert n in MPO["unresolved"]
                continue
            row = rows[n]
            if row["image"] == bild:
                assert row["photograph"] == source
            else:
                assert row["other_photographs"][f"Bild {bild}"] == source
            if row["reading"] == "Image packet before search":
                assert (n, row["image"]) in images


# Historical samples and outcomes, including the larger third draw.
DRAWS = [
    ("", "ba7837de0a0ce0efbf24f161e177104af3336651", 50, 35),
    ("-2", "768c5e2794de5a310d2aa8b195db9a81cea972c8", 50, 31),
    ("-3", "a05a3d888d10d631ca74e83074341ca466f83dc6", 58, 29),
    ("-4", "4fc7e80e6cea2110e5427e898fb27d3160f18b0c", 50, 32),
    ("-5", "a520da1fb264fc93a9d459b395af4c450da0a66f", 50, 29),
    ("-6", "c35744f1a4ac9c25d32cd982fe9fa2c91173f575", 50, 26),
]


def draw_data(suffix):
    return json.loads((ROOT / f"audits/mpo-random{suffix}-draw.json").read_text())


def test_mpo_draws_partition_the_remaining_pool():
    remaining = set(draw_data("")["frame"])
    assert len(remaining) == 308
    # The pilot predates the JSON packets. Include its eleven unpublished attempts.
    earlier = {33, 2527, 2840, 2865, 2998, 3225, 3614, 4068, 6153, 6157, 7281}
    earlier.update(r["mpo"] for r in MPO["matches"] if r["sample"] in {"Initial", "Follow-up"})
    for name in ("mpo-second", "mpo-50", "mpo-50b"):
        earlier.update(n for n, _ in mpo_packet_records(name))
    assert len(earlier) == 144  # 140 attempts and four catalogue checks
    assert earlier.isdisjoint(remaining)

    for suffix, *_ in DRAWS:
        draw = draw_data(suffix)
        assert draw["frame"] == sorted(remaining)
        remaining.difference_update(draw["draw"])
    assert not remaining


@pytest.mark.parametrize("suffix, seed, size, count", DRAWS)
def test_mpo_random_draw(suffix, seed, size, count):
    draw = draw_data(suffix)
    assert draw["seed"] == seed

    def rank(n):
        return hashlib.sha256(f"{seed}:{n}".encode()).digest()

    assert draw["draw"] == sorted(draw["frame"], key=rank)[:size]
    batch = set(draw["draw"])
    images = mpo_packet_records("mpo-random" + suffix)
    assert len(images) == len(batch) == size
    assert {n for n, _ in images} == batch
    sample = "Random" + suffix.replace("-", " ")
    rows = {r["mpo"]: r for r in MPO["matches"] if r["sample"] == sample}
    assert set(rows) <= batch
    assert len(rows) == count
    documented = (ROOT / f"audits/mpo-random{suffix}/README.md").read_text()
    missing = re.findall(r"^- \*\*\[MPO (\d+)\]", documented, re.M)
    assert sorted(map(int, missing)) == sorted(batch - rows.keys())
    # Future revisits may resolve a previously open record under a new sample.
    attempted = set(MPO["unresolved"]) | {r["mpo"] for r in MPO["matches"]}
    assert batch <= attempted
    for (n, bild), source in images.items():
        if n not in rows:
            continue
        row = rows[n]
        if row["image"] == bild:
            assert row["photograph"] == source
            continue
        assert row["reading"] == "Source-assisted"
        assert row["other_photographs"][f"Bild {bild}"] == source
        if suffix == "":
            assert all(f"Bild {bild}" not in item["locus"] for item in row["fragmentarium"]["content"])
        if suffix == "-2":
            # Some first readings cover another part of the same work.
            loci = [item["locus"] for item in row["fragmentarium"]["content"]]
            if n == 11632:
                assert loci == ["Bild 1 (last line), Bild 2"]
            elif n == 11548:
                assert loci == ["Bild 2, Bild 1"]
            else:
                for locus in loci:
                    assert not re.search(rf"\bBild\s+{bild}\b", locus)


def test_mpo_random_report_details():
    rows = {r["mpo"]: r for r in MPO["matches"] if r["sample"].startswith("Random")}
    for n in (295, 28383):
        assert len(rows[n]["fragmentarium"]["content"]) == 2
    assert "persons" not in rows[7660]["fragmentarium"]
    assert rows[28383]["institution"] == "Stockholm, Kungliga biblioteket"

    for n in (83, 11412):
        assert "persons" not in rows[n]["fragmentarium"]
    assert rows[83]["thumbnail"] == rows[83]["photograph"]  # Only 341 pixels wide.
    for n in (3349, 4444):
        assert rows[n]["reading"] == "Source-assisted"
    assert rows[7985]["fragmentarium"]["content"][0]["persons"] == "Gratian"
    assert "persons" not in rows[7985]["fragmentarium"]
    assert rows[28386]["institution"] == "Stockholm, Kungliga biblioteket"
    for n, count in {11390: 3, 11392: 2, 11400: 3, 11403: 3, 11650: 3}.items():
        assert len(rows[n]["fragmentarium"]["content"]) == count

    # The readings of the sewn strip, the damaged Ware leaf and the
    # sophism required comparison even on the original photograph.
    for n in (975, 11425, 11578):
        assert rows[n]["reading"] == "Source-assisted"
    assert rows[28385]["institution"] == "Stockholm, Kungliga biblioteket"
    assert "persons" not in rows[7714]["fragmentarium"]
    assert "persons" not in rows[7930]["fragmentarium"]
    assert rows[7930]["fragmentarium"]["content"][0]["locus"] == "Bild 1, leaf IIv"
    assert len(rows[975]["fragmentarium"]["content"]) == 3
    assert rows[11036]["thumbnail"] == rows[11036]["photograph"]
    assert 11479 not in rows  # Two passages already recorded in 1914.
    assert {8168, 8992, 11260}.isdisjoint(rows)
    assert rows[10534]["reading"] == "Source-assisted"
    assert rows[1515]["image"] == 1
    assert rows[1515]["reading"] == "Source-assisted"
    assert len(rows[7306]["fragmentarium"]["content"]) == 2
    assert rows[3897]["thumbnail"] == rows[3897]["photograph"]

    assert 11633 not in rows  # The play is on pasted paper.
    assert rows[10506]["thumbnail"] == rows[10506]["photograph"]
    assert len(rows[28384]["fragmentarium"]["content"]) == 2
    assert rows[10783]["fragmentarium"]["content"][0]["text_language"] == "Church Slavonic"
    for n in (1458, 3514, 4864):
        assert rows[n]["reading"] == "Source-assisted"

    assert 11566 not in rows  # The archive images repeat the leaf marked S 210a.
    assert rows[10465]["thumbnail"] == rows[10465]["photograph"]
    assert rows[8138]["reading"] == "Source-assisted"
    for n in (8138, 9866, 11606):
        assert "title" not in rows[n]["fragmentarium"]
    items = rows[10653]["fragmentarium"]
    assert "persons" not in items and len(items["content"]) == 2
    assert items["content"][0]["persons"] == "Jacobus de Voragine"
    for n in (11382, 11384, 11385):
        assert rows[n]["fragmentarium"]["content"][0]["text_language"] == "Church Slavonic"

    # The catalogue work is known for 7723 but the passage is still uncertain.
    assert 7723 not in rows
    assert rows[3300]["photograph"] == rows[3300]["thumbnail"]
    assert "title" not in rows[4340]["fragmentarium"]
    assert "Innocen" in rows[9614]["catalogue"]
    assert "Bernard of Parma" in rows[9614]["identification"]
    for n in (11659, 11660):
        assert rows[n]["codex"] == "Codex 1678"
        assert "Nicholas of Lyra" in rows[n]["identification"]
