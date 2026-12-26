"""The displayed attribution must have a traceable scope and source in both collections."""
from datetime import date
from html import escape
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("site_builder", ROOT / "docs/_build_site.py")
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


def ledger(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text())


def test_scholarship_covers_exactly_the_published_records():
    rows = ledger("fragments") + ledger("mpo")["matches"]
    entries = ledger("scholarship")
    by_id = site.scholarship_by_id(entries)
    assert by_id.keys() == {r["id"] for r in rows if site.publishable(r)}
    for entry in entries:
        assert entry["ids"] and entry["title"].strip() and entry["sources"], entry
        assert entry["status"] in site.SCHOLARSHIP_HEADINGS
        if entry["status"] in ("qualified", "open"):
            assert entry["note"].strip(), entry
        date.fromisoformat(entry["checked"])
        for ref in entry["sources"]:
            assert ref["label"].strip()
            if "url" in ref:
                assert not any(c.isspace() for c in ref["url"])
    for row in filter(site.publishable, rows):
        key = row["id"]
        entry = by_id[key]
        assert (entry["status"] == "document") == (row["kind"] == "document"), key
        page = (ROOT / f"docs/{key}.html").read_text()
        assert page.count('id="work-sources"') == 1
        section = site.scholarship(entry)
        before, after = page.split(section)
        assert "Readings and comparison details" in before
        assert ("Proposed catalogue fields" if "mpo" in row else "Fields for the Fragmentarium record") in after
        for ref in entry["sources"]:
            if "url" in ref:
                assert f'href="{escape(ref["url"])}" target="_blank" rel="noopener noreferrer"' in section


def test_duplicate_ids_cannot_silently_replace_an_attribution():
    with pytest.raises(ValueError, match="F-test"):
        site.scholarship_by_id([{"ids": ["F-test"]}, {"ids": ["MPO-1", "F-test"]}])


def test_print_reference_and_uncertain_attribution_are_visible_and_escaped():
    rendered = site.scholarship(dict(title="A < B", author="A & B", status="open",
                                     note="Author <unknown>.", sources=[{"label": "Catalogue <1>"}]))
    assert "Open question" in rendered and "A &amp; B" in rendered and "A &lt; B" in rendered
    assert "Author &lt;unknown&gt;" in rendered and "Catalogue &lt;1&gt;" in rendered
    assert "<a " not in rendered


def test_disputed_print_and_index_have_no_unqualified_author():
    entries = site.scholarship_by_id(ledger("scholarship"))
    assert "Bindo de Senis" in entries["MPO-10675"]["note"]
    for row in ledger("fragments") + ledger("mpo")["matches"]:
        if row["id"] in {"MPO-10675", "F-bm2h"}:
            assert not row["fragmentarium"].get("persons")
            assert not row["fragmentarium"]["content"][0].get("persons")
    assert entries["F-e8dj"] is entries["MPO-11562"]
    assert entries["MPO-1518"] is not entries["MPO-11562"]



def test_unsafe_reference_is_refused():
    with pytest.raises(ValueError, match="Invalid scholarship URL"):
        site.scholarship(dict(title="Example", status="reference",
                              sources=[{"label": "Catalogue", "url": "javascript:alert(1)"}]))
