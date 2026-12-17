"""Publication gate, stale-page cleanup and identification date semantics."""
from collections import Counter
import datetime
import html
import importlib.util
import json
from pathlib import Path
import re
import shutil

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


def test_recent_discoveries_link_to_published_reports_only():
    page = (ROOT / 'docs/index.html').read_text()
    controls, table = page.split('<tbody>')
    picks = json.loads((ROOT / 'data/discoveries.json').read_text())
    featured = re.findall(r'<a class="discovery" href="([^"]+)\.html">', controls)
    ids = re.findall(r'<tr [^>]*data-id="([^"]+)"', table)
    assert featured == [key for key in ids if key in picks][:3]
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


def test_compact_rows_keep_the_full_identification_and_original_catalogue_entry():
    page = (ROOT / 'docs/index.html').read_text()
    headers, body = page.split('<tbody>')
    assert headers.index('>Identification</th>') < headers.index('data-sort-key="fragment"')
    rendered = {key: row for key, row in re.findall(r'<tr [^>]*data-id="([^"]+)">(.*?)</tr>', body, re.S)}
    records = json.loads((ROOT / 'data/fragments.json').read_text())
    records.extend(site.mpo_rows(json.loads((ROOT / 'data/mpo.json').read_text())))
    for record in filter(site.publishable, records):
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
        assert row.count('target="_blank"') == 1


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
    (tmp_path / 'data/discoveries.json').write_text(json.dumps(picks))
    site.build()
    index = (docs / 'index.html').read_text()
    assert index.count('class="discovery"') == 2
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
    assert not old_page.exists()
    assert not old_mpo.exists()
    assert f'href="{removed["id"]}.html"' not in (docs / "index.html").read_text()
    assert not stale.exists()
    assert not (docs / 'review.html').exists()
    assert archive.read_text() == 'historical artifact'
    for page in docs.glob('*.html'):
        assert f'href="{withdrawn["id"]}.html"' not in page.read_text()
