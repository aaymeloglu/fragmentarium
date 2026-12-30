"""Publication gate, stale-page cleanup and identification date semantics."""
from collections import Counter
import datetime
import html
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import passages
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("site_builder", ROOT / "docs/_build_site.py")
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


def test_publication_requires_identification_and_high_confidence():
    for status in ('identified', 'partial', 'unidentified'):
        for confidence in ('high', 'medium', 'low', 'none'):
            assert site.publishable(dict(status=status, confidence=confidence)) == (
                status == 'identified' and confidence == 'high')


def test_identifications_already_in_the_literature_are_not_published():
    row = dict(status='identified', confidence='high')
    assert site.publishable(row)
    assert not site.publishable(dict(row, known_from='Edition, 2010'))


def test_subject_counts_cover_both_catalogues():
    page = (ROOT / 'docs/index.html').read_text()
    controls, table = page.split('<tbody>')
    counts = Counter(re.findall(r'<tr data-holding="[^"]*" data-kind="([^"]+)"', table))
    buttons = re.findall(r'<button type="button" data-kind="([^"]*)" aria-pressed="(true|false)">[^<]+<span>(\d+)</span>', controls)
    assert set(counts) == set(site.KINDS)
    assert buttons[0] == ('', 'true', str(sum(counts.values())))
    assert sorted(buttons[1:]) == sorted((key, 'false', str(n)) for key, n in counts.items())


def test_selected_discoveries_follow_editorial_order_and_link_to_published_reports():
    page = (ROOT / 'docs/index.html').read_text()
    controls, table = page.split('<tbody>')
    picks = json.loads((ROOT / 'data/discoveries.json').read_text())
    featured = re.findall(r'<a class="discovery" href="([^"]+)\.html">', controls)
    ids = re.findall(r'<tr [^>]*data-id="([^"]+)"', table)
    assert 'Selected discoveries' in controls
    assert featured == [key for key in picks if key in ids][:3]
    for key in featured:
        assert html.escape(picks[key]['title']) in controls
        assert html.escape(picks[key]['summary']) in controls
        assert (ROOT / 'docs' / f'{key}.html').is_file()
    assert site.discoveries([]) == ''


def test_index_has_only_identifications_and_original_dates():
    data = json.loads((ROOT / 'data/fragments.json').read_text())
    page = (ROOT / 'docs/index.html').read_text()
    assert 'Date identified' in page
    assert 'Confidence' not in page
    assert 'confidence' not in page
    table = page.split('<tbody>')[1]
    for row in data:
        link = f'href="{row["id"]}.html"'
        assert (link in page) == site.publishable(row)
        assert (link in table) == site.publishable(row)
        if site.publishable(row):
            rendered = next(part for part in table.split('<tr') if link in part)
            assert f'data-sort="{row["identified_on"]}"' in rendered
            assert f'datetime="{row["identified_on"]}"' in rendered
    assert '<button class="sort" type="button">Date identified' in page


def test_index_rows_are_short_and_filterable():
    data = json.loads((ROOT / 'data/fragments.json').read_text())
    page = (ROOT / 'docs/index.html').read_text()
    assert 'id="q"' in page and 'id="holding"' in page and 'id="kind"' in page
    table = page.split('<tbody>')[1]
    for row in filter(site.publishable, data):
        rendered = next(part for part in table.split('<tr') if f'href="{row["id"]}.html"' in part)
        assert f'data-kind="{row["kind"]}"' in rendered
        # The evidence note belongs to the report page, not the index.
        assert html.escape(row['note']) not in page
        assert html.escape(row['note']) in (ROOT / f'docs/{row["id"]}.html').read_text()


@pytest.mark.parametrize("filename, heading", [("index.html", "Identification"), ("passages.html", "Passage")])
def test_compact_rows_keep_the_full_identification_and_original_catalogue_entry(filename, heading):
    page = (ROOT / 'docs' / filename).read_text()
    headers, body = page.split('<tbody>')
    assert headers.index(f'>{heading}</th>') < headers.index('data-sort-key="fragment"')
    rendered = {key: row for key, row in re.findall(r'<tr [^>]*data-id="([^"]+)">(.*?)</tr>', body, re.S)}
    records = json.loads((ROOT / 'data/fragments.json').read_text())
    records.extend(site.mpo_rows(json.loads((ROOT / 'data/mpo.json').read_text())))
    expected = [r for r in records if site.publishable(r)
                and bool(r.get("passage_of")) == (filename == "passages.html")]
    assert set(rendered) == {r["id"] for r in expected}
    for record in expected:
        key = record["id"]
        row = rendered[key]
        report = f'<a class="report" href="{key}.html">'
        assert row.index(report) < row.index('class="fragment"')
        title = row.split(report)[1].split('</a>')[0]
        assert html.unescape(re.sub(r'<[^>]+>', '', title)) == record["identification"]
        details = row.split('<details>')[1].split('</details>')[0]
        subject = html.escape(site.KINDS[record["kind"]])
        assert f'<summary aria-label="Details · {subject} for {key}">' in details
        assert html.escape(record["catalogue_title"]) in details
        assert html.escape(record["catalogue_date"]) in details
        source = row.split('<a class="source"')[1].split('</a>')[0]
        assert f'href="{html.escape(record["record"])}">{key}' in source
        assert 'target="_blank"' in source and 'rel="noopener noreferrer"' in source
        assert 'opens in a new tab' in source
        assert row.replace(details, '').count('target="_blank"') == 1


def test_passage_pairs_lead_the_page_and_open_in_a_new_tab():
    ledgers = json.loads((ROOT / 'data/fragments.json').read_text())
    ledgers.extend(site.mpo_rows(json.loads((ROOT / 'data/mpo.json').read_text())))
    rows = [r for r in ledgers if site.publishable(r)]
    assert not [r['id'] for r in ledgers if 'passages' in r and r not in rows]
    assert [r for r in rows if 'passages' in r]
    for r in rows:
        text = (ROOT / 'docs' / f'{r["id"]}.html').read_text()
        lead, details = text.split('<details>', 1)
        note = html.escape(r['note'])
        if 'passages' not in r:
            assert 'class="pair"' not in text and note in lead, r['id']
            continue
        pair = r['passages']
        assert not passages.faults(r, (ROOT / 'fragments' / r['id'] / 'README.md').read_text()), r['id']
        block = lead.split('<div class="pair">')[1].split('</div>')[0]
        assert block.count('<figure>') == block.count('loading="lazy"') == 2, r['id']
        assert block.count('<a ') == block.count('target="_blank" rel="noopener noreferrer"') == 4, r['id']
        assert (note in lead) == ('summary' not in pair), r['id']
        assert 'summary' not in pair or note in details, r['id']
        assert html.escape(r['verify']) in details, r['id']


@pytest.mark.parametrize("filename", ["index.html", "passages.html"])
def test_source_updates_are_evidence_based_and_separate_from_identification_dates(filename):
    updates = json.loads((ROOT / 'data/catalogue-updates.json').read_text())
    data = json.loads((ROOT / 'data/fragments.json').read_text())
    data.extend(site.mpo_rows(json.loads((ROOT / 'data/mpo.json').read_text())))
    published = {r["id"] for r in data if site.publishable(r)
                 and bool(r.get("passage_of")) == (filename == "passages.html")}
    assert updates.keys() <= {r["id"] for r in data}
    headers, body = (ROOT / 'docs' / filename).read_text().split('<tbody>')
    listed = set(re.findall(r'data-status="updated" data-id="([^"]+)"', body))
    assert listed == published.intersection(updates)
    assert set(re.findall(r'data-status="unrecorded" data-id="([^"]+)"', body)) == published - listed
    assert f'Catalogue updated ({len(listed)})' in headers
    assert f'No update recorded ({len(published) - len(listed)})' in headers
    for key, update in updates.items():
        source = urlsplit(update["url"])
        assert source.scheme == 'https' and source.netloc
        assert datetime.date.fromisoformat(update["checked_on"])
        assert update["title"].strip()
        if key in published:
            row = body.split(f'data-id="{key}">')[1].split('</tr>')[0]
            assert 'Catalogue updated</small>' in row
            assert html.escape(update["title"]) in row
            assert html.escape(update["url"]) in row
            assert 'Source checked ' + update['checked_on'] in row
            if update.get('note'):
                assert html.escape(update['note']) in row


def test_mpo_update_can_point_to_a_release_separate_from_the_image_viewer():
    change = dict(title="A & B", checked_on="2026-12-17", url="https://example.org/release")
    rendered = site.catalogue_change(change, "https://example.org/viewer")
    assert 'href="https://example.org/release"' in rendered and "A &amp; B" in rendered
    assert 'href=' not in site.catalogue_change(change, change['url'])
    assert site.catalogue_change(None, change['url']) == ''


def test_rebuild_removes_withdrawn_pages_and_allows_ledger_only_attempt(tmp_path, monkeypatch):
    shutil.copytree(ROOT / 'data', tmp_path / 'data')
    shutil.copytree(ROOT / 'fragments', tmp_path / 'fragments')
    docs = tmp_path / 'docs'
    docs.mkdir()
    data_path = tmp_path / 'data/fragments.json'
    data = json.loads(data_path.read_text())
    published = [r for r in data if site.publishable(r)]
    # Distinct dates ensure the initial order is chronological, not report order.
    for i, row in enumerate(published):
        row['identified_on'] = (datetime.date(2026, 1, 1) + datetime.timedelta(days=i)).isoformat()
    data_path.write_text(json.dumps(data))
    monkeypatch.setattr(site, 'ROOT', tmp_path)
    monkeypatch.setattr(site, 'DOCS', docs)
    # Editorial selections cannot keep a withdrawn report on the homepage.
    mpo = json.loads((tmp_path / 'data/mpo.json').read_text())
    picks = {row['id']: {'title': 'Featured', 'summary': 'Example'} for row in [published[0], mpo['matches'][0]]}
    passage = next(row for row in mpo['matches'] if row.get('passage_of'))
    featured = dict(picks)
    featured[passage['id']] = {'title': 'Passage', 'summary': 'Already named'}
    (tmp_path / 'data/discoveries.json').write_text(json.dumps(featured))
    changes = {key: dict(title='Revised record', checked_on='2026-12-17', url='https://example.org/release')
               for key in picks}
    (tmp_path / 'data/catalogue-updates.json').write_text(json.dumps(changes))
    site.build()
    index = (docs / 'index.html').read_text()
    assert 'Catalogue updated (2)' in index
    assert index.count('class="discovery"') == 2
    assert re.findall(r'<a class="discovery" href="([^"]+)\.html">', index) == list(picks)
    table = index.split('<tbody>')[1]
    positions = [table.index(f'href="{r["id"]}.html"') for r in reversed(published)]
    assert positions == sorted(positions)

    withdrawn = published[0]
    old_page = docs / f'{withdrawn["id"]}.html'
    assert old_page.exists()
    withdrawn.update(status='partial', confidence='medium', identified_on=None)
    # Neither an unresolved attempt nor a new attempt needs a folder/report.
    shutil.rmtree(tmp_path / 'fragments' / withdrawn['id'])
    data.append(dict(withdrawn, id='F-zzzz', order=999))
    data_path.write_text(json.dumps(data))
    mpo_path = tmp_path / 'data/mpo.json'
    mpo = json.loads(mpo_path.read_text())
    removed = mpo['matches'][0]
    removed['known_from'] = 'Earlier identification'
    for row in mpo['matches']:
        if row.get('passage_of'):
            row['known_from'] = 'Earlier placement'
    mpo_path.write_text(json.dumps(mpo))
    old_mpo = docs / f'{removed["id"]}.html'
    assert old_mpo.is_file()
    stale = docs / 'F-zzzz.html'
    stale.write_text('obsolete report')
    (docs / 'review.html').write_text('old review links')
    archive = docs / 'runs/before/F-zzzz.html'
    archive.parent.mkdir(parents=True)
    archive.write_text('historical artifact')
    site.build()
    assert 'Catalogue updated (0)' in (docs / 'index.html').read_text()
    assert not (docs / 'passages.html').exists()
    assert 'href="passages.html"' not in (docs / 'index.html').read_text()
    assert not old_page.exists()
    assert not old_mpo.exists()
    assert f'href="{removed["id"]}.html"' not in (docs / "index.html").read_text()
    assert not stale.exists()
    assert not (docs / 'review.html').exists()
    assert archive.read_text() == 'historical artifact'
    for page in docs.glob('*.html'):
        assert f'href="{withdrawn["id"]}.html"' not in page.read_text()


def test_browse_by_work_keeps_generic_descriptions_separate():
    def work(title, kind="theology"):
        return site.work_title({"kind": kind, "fragmentarium": {"title": title}})

    assert work("Missal", "liturgy") == ""
    assert site.work_title({"kind": "law", "fragmentarium": {}}) == ""
    assert work("Nicholas of Lyra, Postilla litteralis super Psalmos") == work(
        "Nicolaus de Lyra, Postilla litteralis super Bibliam")
    assert work("Ludolph of Saxony, Vita Iesu Christi") == work("Ludolph of Saxony, Vita Christi")
    assert work("Nicholas of Gorran, In Psalmos") != work("Peter of Herentals, Collectarium in Psalmos")
