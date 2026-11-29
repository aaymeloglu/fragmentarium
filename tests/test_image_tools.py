"""Local crop geometry, GW reproduction-link parsing and Google Books search-inside parsing."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_strip_boxes_cover_image_and_overlap():
    lc = load("localcrop")
    bs = lc.boxes(7706, 11459, strips=6, columns=2, overlap=0.1)
    assert len(bs) == 12
    for col in (0, 1):
        ys = [b for c, _, b in bs if c == col]
        assert ys[0][1] == 0 and ys[-1][3] == 11459
        for a, b in zip(ys, ys[1:]):
            assert b[1] < a[3], "adjacent bands must share lines"
    xs = sorted({(b[0], b[2]) for _, _, b in bs})
    assert xs[0][0] == 0 and xs[-1][1] == 7706 and xs[1][0] < xs[0][1]
    for _, _, (x0, y0, x1, y1) in bs:
        assert 0 <= x0 < x1 <= 7706 and 0 <= y0 < y1 <= 11459


def test_strip_boxes_reject_bad_arguments():
    lc = load("localcrop")
    for kw in (dict(strips=0), dict(strips=2, columns=0), dict(strips=2, overlap=1.0)):
        with pytest.raises(ValueError):
            lc.boxes(100, 100, **kw)


def test_cut_respects_bounds_rotation_and_width():
    Image = pytest.importorskip("PIL.Image")
    lc = load("localcrop")
    im = Image.new("RGB", (400, 300), "white")
    im.putpixel((10, 20), (0, 0, 0))
    c = lc.cut(im, (0, 0, 200, 100))
    assert c.size == (200, 100) and c.getpixel((10, 20)) == (0, 0, 0)
    r = lc.cut(im, (0, 0, 200, 100), rotate=180)
    assert r.size == (200, 100) and r.getpixel((189, 79)) == (0, 0, 0)
    assert lc.cut(im, (0, 0, 200, 100), width=400).size == (400, 200)
    with pytest.raises(ValueError):
        lc.cut(im, (0, 0, 500, 100))


def test_gw_page_lists_scans_not_catalogue_plumbing():
    gw = load("gw")
    page = '''<html><head><title>GW. Incunable M32924</title></head><body>
      <b>M32924</b> Pharetra doctorum. [Strassburg: Johann Mentelin, nicht nach 1472]. 2&deg;
      Reproduktionen: <a href="http://daten.digitale-sammlungen.de/0007/bsb00078844/images/">M&uuml;nchen SB</a>
      <a href="https://gallica.bnf.fr/ark:/12148/bpt6k8713360t">Paris BN</a>. HC 12908.
      <a href="http://purl.org/dc/terms/">x</a><a href="https://d-nb.info/gnd/118783319">y</a>
      <a href="http://b-gwshow01.pk.de/docs/M32924.htm">z</a></body></html>'''
    heading, links = gw.parse(page)
    assert "Mentelin" in heading and "1472" in heading and "Reproduktionen" not in heading
    assert links == ["http://daten.digitale-sammlungen.de/0007/bsb00078844/images/",
                     "https://gallica.bnf.fr/ark:/12148/bpt6k8713360t"]


def test_gbwithin_reads_page_numbers_and_builds_exact_volume_query():
    gb = load("gbwithin")
    response = {"number_of_results": 2, "search_results": [
        {"page_id": "PA9", "page_number": "9", "snippet_text": "... nec ad oculum  nec ad intellectum ..."},
        {"page_id": "PP3", "snippet_text": "front matter"},
        {"page_id": "PA12", "page_number": "12", "snippet_text": "... <b>ad oculum</b> dicitur &#39;x&#39; ..."}]}
    assert gb.hits(response) == [("9", "... nec ad oculum nec ad intellectum ..."), ("", "front matter"),
                                 ("12", "... ad oculum dicitur 'x' ...")]
    assert gb.hits({"number_of_results": 0}) == []
    u = gb.url("tWdJAAAAYAAJ", '"ad oculum"')
    assert "id=tWdJAAAAYAAJ" in u and "q=%22ad+oculum%22" in u and "jscmd=SearchWithinVolume&" in u


def test_bnf_manifest_addresses_are_rewritten_to_the_api_host():
    iiif = load("iiif")
    base, ext, scale = iiif.image_base("https://gallica.bnf.fr/iiif/ark:/12148/btv1b84386681/f219")
    assert base == "https://openapi.bnf.fr/iiif/image/v3/ark:/12148/btv1b84386681/f219"
    assert ext == "default.jpg" and scale == 1.0
    other = "https://fragmentarium.ms/loris/F-z56d/x.jp2"
    assert iiif.image_base(other) == (other, "default.jpg", 2.0)


def test_tilepacket_grid_covers_box_with_overlap():
    tp = load("tilepacket")
    tiles = tp.grid((100, 200, 1100, 2200), cols=2, rows=4, overlap=0.1)
    assert len(tiles) == 8
    assert min(t[0] for t in tiles) == 100 and max(t[2] for t in tiles) == 1100
    assert min(t[1] for t in tiles) == 200 and max(t[3] for t in tiles) == 2200
    assert tiles[0][2] > tiles[1][0], "neighbouring columns must share pixels"
    assert tiles[0][3] > tiles[2][1], "neighbouring rows must share lines"
    for bad in (dict(cols=0, rows=1), dict(cols=1, rows=1, overlap=1.0)):
        with pytest.raises(ValueError):
            tp.grid((0, 0, 10, 10), **bad)
    with pytest.raises(ValueError):
        tp.grid((5, 0, 5, 10), 1, 1)


def test_schneyer_query_is_scoped_to_one_volume_and_highlights_are_flattened():
    sch = load("schneyer")
    u = sch.url('"ter flevit"', "repertoriumderla0004schn")
    assert "identifier%3Arepertoriumderla0004schn" in u and "%22ter%20flevit%22" in u
    response = {"hits": {"hits": [{"highlight": {"text": ["a  {{{ter flevit}}}\n b", "c"]}}, {}]}}
    assert sch.highlights(response) == ["a {{{ter flevit}}} b", "c"]
    assert sch.highlights({}) == []
    assert len(sch.VOLUMES) == 9


def test_hspsearch_rows_carry_digital_links_and_matched_passages():
    hsp = load("hspsearch")
    assert "q=%22De+regiminibus%22" in hsp.url('"De regiminibus"')
    response = {"metadata": {"highlighting": {"d1": {"text": ["Sermones  <em>Ungarus</em>\n f. 55r"]}}},
                "payload": [{"hspObject": {"id": "o1", "settlement-display": "Leipzig", "repository-display": "UB",
                                           "idno-display": "Ms 720", "orig-date-lang-display": "13. Jh."},
                             "hspDescriptions": [{"id": "d1"}],
                             "hspDigitizeds": [{"manifest-url-display": "https://example.org/manifest.json"}, {}]}]}
    assert hsp.rows(response) == [("Leipzig", "UB", "Ms 720", "13. Jh.", ["https://example.org/manifest.json"],
                                   ["Sermones Ungarus f. 55r"])]
    assert hsp.rows({}) == []


def _exlibris(number):
    import base64, json, urllib.parse
    token = json.dumps({"key": f"INST/storage/aa/9100_2022_{number:04d}_MA.jpg", "rep_id": "1"}).encode()
    return "https://img.example/iiif/2/" + urllib.parse.quote(base64.b64encode(token).decode(), safe="")


def test_shared_image_is_corrected_only_when_the_expected_file_has_the_manifest_size():
    iiif = load("iiif")
    # Canvases 0-5; the manifest wrongly gives canvases 3 and 4 the image of canvas 0.
    bases = [_exlibris(n) for n in (1, 2, 3, 1, 1, 6)]
    sizes = [(100, 200), (300, 200), (300, 201), (300, 202), (300, 203), (300, 204)]
    on_server = {"INST/storage/aa/9100_2022_0004_MA.jpg": (300, 202), "INST/storage/aa/9100_2022_0005_MA.jpg": (999, 999)}
    fixed, notes = iiif.resolve_duplicates(bases, sizes, probe=lambda base: on_server[iiif._token(base)["key"]])
    assert notes[0] is None and fixed[0] == bases[0], "the rightful owner of the image is left alone"
    assert iiif._token(fixed[3]) == {"key": "INST/storage/aa/9100_2022_0004_MA.jpg", "rep_id": "1"}
    assert notes[3].startswith("corrected")
    assert fixed[4] == bases[4] and notes[4].startswith("FAULT"), "a size mismatch must not be 'corrected'"
    assert [notes[i] for i in (1, 2, 5)] == [None, None, None]


def test_shared_image_without_a_numbering_pattern_is_flagged_not_guessed():
    iiif = load("iiif")
    plain = ["https://lib.example/a.jp2", "https://lib.example/a.jp2", "https://lib.example/b.jp2"]

    def probe(base):
        raise AssertionError("nothing to probe when no replacement can be derived")
    fixed, notes = iiif.resolve_duplicates(plain, [(1, 1)] * 3, probe=probe)
    assert fixed == plain
    assert notes[0] is None and notes[1].startswith("FAULT") and notes[2] is None
    # Too few sound canvases to trust a pattern: flag, do not correct.
    few = [_exlibris(1), _exlibris(1), _exlibris(3)]
    fixed, notes = iiif.resolve_duplicates(few, [(1, 1)] * 3, probe=probe)
    assert fixed == few and notes[1].startswith("FAULT")


def test_distinct_images_need_no_probe_and_get_no_notes():
    iiif = load("iiif")

    def probe(base):
        raise AssertionError("must not contact the server when no image is shared")
    bases = [_exlibris(n) for n in (1, 2, 3)]
    assert iiif.resolve_duplicates(bases, [(1, 1)] * 3, probe=probe) == (bases, [None, None, None])


def test_contact_sheet_layout_covers_every_canvas_once():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))  # contactsheet imports its sibling iiif
    cs = load("contactsheet")
    sheets = cs.layout(19, per_sheet=8, columns=4)
    assert [len(s) for s in sheets] == [8, 8, 3]
    assert [i for s in sheets for i, _, _ in s] == list(range(19))
    assert sheets[0][5] == (5, 1, 1) and sheets[2][0] == (16, 0, 0)


BNF_RESULTS = '''<a href="recalculFacets.html?val=https://gallica.bnf.fr/ark:/12148/btv1b9068482p&amp;filtre=Dao" target="_parent">Latin 15972&nbsp;(1)</a>
<a href="recalculFacets.html?val=https://gallica.bnf.fr/ark:/12148/btv1b8479002m&amp;filtre=Dao" target="_parent">Latin 1597&nbsp;(1)</a>
<a title="Consulter ce r&eacute;sultat" href="./ark:/12148/cc764712" target="_blank">Latin 15972 . Sermons.</a>'''
BNF_MANIFEST = {'label': {'fr': ['BnF. Département des Manuscrits. Latin 15972']}, 'items': [
    {'label': {'fr': ['1r']}, 'width': 6850, 'height': 4650, 'items': [{'items': [{'body': {
        'id': 'https://openapi.bnf.fr/iiif/image/v3/ark:/12148/btv1b9068482p/f1/full/max/0/default.webp',
        'service': [{'id': 'https://openapi.bnf.fr/iiif/image/v3/ark:/12148/btv1b9068482p/f1'}]}}]}]}]}


def test_bnf_shelfmark_is_matched_whole_and_the_manifest_label_checked():
    bnf = load("bnf")
    assert bnf.identifiers('latin 15972', BNF_RESULTS) == ['btv1b9068482p']
    assert bnf.identifiers('Latin 159', BNF_RESULTS) == []
    asked = []

    def fetch(url):
        asked.append(url)
        return json.dumps(BNF_MANIFEST).encode() if 'manifest' in url else BNF_RESULTS.encode()
    assert bnf.resolve('Latin 15972', fetch)[0] == 'btv1b9068482p'
    assert not any(url.startswith('https://gallica.bnf.fr') for url in asked)
    with pytest.raises(SystemExit):
        bnf.resolve('Latin 1597', fetch)  # in the catalogue, but the manifest served names another shelfmark
    with pytest.raises(SystemExit):
        bnf.resolve('Latin 4', fetch)


def test_bnf_catalogue_links_over_http_are_read():
    # The catalogue switched its Gallica links to http; the lookup found nothing until this was allowed.
    page = BNF_RESULTS.replace('val=https://', 'val=http://')
    assert load("bnf").identifiers('Latin 15972', page) == ['btv1b9068482p']


def test_bnf_citation_forms_map_to_the_catalogue_form():
    bnf = load("bnf")
    for cited in ('NAL 999', 'nal 999', 'Nouvelle acquisition latine 999', 'nouvelles acquisitions latines 999',
                  'nouv. acq. lat. 999', 'n.a.l. 999'):
        assert bnf.canonical(cited) == 'NAL 999', cited
    assert bnf.canonical('lat. 14174') == 'Latin 14174'
    assert bnf.canonical('Latin  14174') == 'Latin 14174'
    assert bnf.canonical('nouv. acq. fr. 6') == 'NAF 6'
    assert bnf.canonical('fr. 123') == 'Français 123'
    assert bnf.canonical('Arsenal 5') == 'Arsenal 5'


def test_bnf_canvases_take_the_api_image_service_and_allow_no_upscaling():
    bnf = load("bnf")
    assert bnf.canvases_of(BNF_MANIFEST) == [{
        'label': '1r', 'base': 'https://openapi.bnf.fr/iiif/image/v3/ark:/12148/btv1b9068482p/f1',
        'ext': 'default.jpg', 'w': 6850, 'h': 4650, 'max_scale': 1.0, 'note': None}]


def _page(lines=30, pitch=40, width=900, ink=60, paper=225, sideways=False):
    """A synthetic leaf on a dark background: `lines` rows of dashed ink with the given pitch."""
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    h = lines * pitch + 2 * pitch
    a = np.full((h, width), paper, dtype=np.uint8)
    rng = np.random.default_rng(1)
    for i in range(lines):
        y = pitch + i * pitch
        x = 40 + int(rng.integers(0, 30))
        while x < width - 60:
            n = int(rng.integers(8, 60))  # words of irregular length and spacing, as in script
            a[y:y + pitch // 3, x:x + n] = ink
            x += n + int(rng.integers(6, 20))
    canvas = np.full((h + 200, width + 200), 20, dtype=np.uint8)
    canvas[100:100 + h, 100:100 + width] = a
    if sideways:
        canvas = canvas.T.copy()
    return Image.fromarray(canvas).convert("RGB")


def _fns(im):
    def full(w):
        return im.resize((w, max(1, round(im.size[1] * w / im.size[0]))))

    def region(box, w):
        c = im.crop(box)
        return c.resize((w, max(1, round(c.size[1] * w / c.size[0])))) if w != c.size[0] else c
    return full, region


def test_probe_measures_line_pitch_and_cuts_a_sample(tmp_path):
    pr = load("probe")
    im = _page(lines=30, pitch=40)
    full, region = _fns(im)
    res = pr.probe_image(full, region, *im.size, tmp_path, "t", enh=True)
    leaf = max(res, key=lambda m: m["size"][0] * m["size"][1])
    assert leaf["orient"] == "rows" and abs(leaf["pitch"] - 40) <= 3
    assert 25 <= leaf["lines"] <= 36 and leaf["score"] > 0.3
    x0, y0, x1, y1 = leaf["samples"][0]["box"]
    assert 80 <= x0 and x1 <= im.size[0] - 80 and y1 - y0 <= 16 * 43
    assert Path(leaf["samples"][0]["enhanced"]).exists()


def test_probe_finds_sideways_text_and_reports_blank_as_irregular(tmp_path):
    pr = load("probe")
    im = _page(lines=30, pitch=40, sideways=True)
    full, region = _fns(im)
    leaf = max(pr.probe_image(full, region, *im.size, tmp_path, "s"), key=lambda m: m["size"][0] * m["size"][1])
    assert leaf["orient"] == "cols" and abs(leaf["pitch"] - 40) <= 3
    blank = _page(lines=30, pitch=40, ink=225)
    full, region = _fns(blank)
    leaf = max(pr.probe_image(full, region, *blank.size, tmp_path, "b"), key=lambda m: m["size"][0] * m["size"][1])
    assert leaf["score"] < 0.15 and leaf["samples"]


def test_probe_ranks_text_above_coloured_objects_and_honours_box_and_flip(tmp_path):
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    pr = load("probe")
    leaf = np.asarray(_page(lines=30, pitch=40)).copy()
    h, w, _ = leaf.shape
    canvas = np.full((h, w + 500, 3), 20, dtype=np.uint8)
    canvas[:, :w] = leaf
    rng = np.random.default_rng(2)
    canvas[100:500, w + 100:w + 400] = rng.integers(0, 255, (400, 300, 3), dtype=np.uint8)  # colour chart
    canvas[100:500, w + 100:w + 400, 0] = 230
    im = Image.fromarray(canvas)
    full, region = _fns(im)
    res = pr.probe_image(full, region, *im.size, tmp_path, "c")
    assert res[0]["rank"] >= res[-1]["rank"] and not res[0]["colourful"]
    assert any(m["colourful"] for m in res)
    only = (200, 200, 600, 700)
    res = pr.probe_image(full, region, *im.size, tmp_path, "b", only=only, flip="h")
    assert len(res) == 1 and res[0]["box"] == list(only)
    x0, y0, x1, y1 = res[0]["samples"][0]["box"]
    sample = Image.open(res[0]["samples"][0]["file"])
    assert sample.size[0] == x1 - x0
    expected = im.crop((x0, y0, x1, y1)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    assert abs(np.asarray(sample, dtype=int) - np.asarray(expected, dtype=int)).mean() < 8


def test_iiif_get_retries_transient_errors_and_tolerates_bad_certificates(monkeypatch):
    import ssl
    import urllib.error
    iiif = load("iiif")
    calls = []

    class Resp:
        def read(self):
            return b"ok"

    def fake(req, timeout=None, context=None):
        calls.append(context)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 404, "nf", {}, None)
        if len(calls) == 2:
            raise urllib.error.URLError(ssl.SSLCertVerificationError("bad cert"))
        return Resp()
    monkeypatch.setattr(iiif.urllib.request, "urlopen", fake)
    monkeypatch.setattr("time.sleep", lambda s: None)
    assert iiif.get("https://example.org/x", tries=3) == b"ok"
    assert calls[0] is None and calls[1] is None and calls[2] is not None

    def gone(req, timeout=None, context=None):
        raise urllib.error.HTTPError(req.full_url, 403, "no", {}, None)
    monkeypatch.setattr(iiif.urllib.request, "urlopen", gone)
    with pytest.raises(urllib.error.HTTPError):
        iiif.get("https://example.org/y")


def test_tilepacket_counts_overviews_once_per_view_and_every_tile():
    tp = load("tilepacket")
    areas = [[0, [0, 0, 1, 0.5], 3, 2, 0], [0, [0, 0.5, 1, 1], 3, 2, 0], [1, [0, 0, 1, 1], 2, 2, 90],
             [1, [0, 0, 1, 1], 1, 1, 0, "mirror"]]
    assert tp.count(areas) == 3 + (6 + 6 + 4 + 1)


def test_tilepacket_null_grid_grows_tiles_until_the_packet_fits():
    tp = load("tilepacket")
    sizes = {0: (7360, 4912), 1: (7360, 4912)}
    small = tp.auto_grid([[0, [0.2, 0.2, 0.6, 0.6], None, None, 0]], sizes)
    assert small[0][2:4] == [2, 2]  # 2944 x 1965 px at 1500 px tiles
    big = tp.auto_grid([[c, [0, 0, 1, 1], None, None, 0] for c in (0, 1)], sizes, max_images=40)
    assert tp.count(big) <= 40
    assert tp.count(tp.auto_grid([[c, [0, 0, 1, 1], None, None, 0] for c in (0, 1)], sizes, max_images=99)) > 40
    fixed = [[0, [0, 0, 1, 1], 5, 5, 0]]
    assert tp.auto_grid(fixed, sizes) == fixed  # an explicit grid is left alone


def test_tilepacket_mirrors_offset_tiles(tmp_path):
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    tp = load("tilepacket")
    cache = tmp_path / "cache" / "F-test"
    cache.mkdir(parents=True)
    a = np.zeros((40, 60, 3), dtype=np.uint8)
    a[:, :20] = 255  # bright left third
    Image.fromarray(a).save(cache / "canvas-0-w60.jpg", quality=100)
    (cache / "acquisition.json").write_text(json.dumps({"sources": [{"canvas": 0, "source": "https://example.org/i", "label": "1r"}]}))
    out = tp.build("F-test", [[0, [0, 0, 1, 1], 1, 1, 0, "mirror"]], str(tmp_path / "cache"),
                   str(tmp_path / "work"), str(tmp_path / "packet"), 0.0, 100)
    tile = np.asarray(Image.open(out["files"][1]).convert("L"), dtype=int)
    assert tile[:, -15:].mean() > 200 and tile[:, :15].mean() < 50, "the bright side must move to the right"
    assert "mirrored left to right" in out["sources"][1]


def test_tilepacket_masks_modern_additions_in_overview_and_tiles(tmp_path):
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    tp = load("tilepacket")
    cache = tmp_path / "cache" / "F-test"
    cache.mkdir(parents=True)
    Image.fromarray(np.full((40, 60, 3), 255, dtype=np.uint8)).save(cache / "canvas-0-w60.jpg", quality=100)
    (cache / "acquisition.json").write_text(json.dumps({"sources": [{"canvas": 0, "source": "https://example.org/i", "label": "1r"}]}))
    out = tp.build("F-test", [[0, [0, 0, 1, 1], 1, 1, 0]], str(tmp_path / "cache"), str(tmp_path / "work"),
                   str(tmp_path / "packet"), 0.0, 100, mask=[[0, [0, 0, 0.5, 1]]])
    for f in out["files"]:
        im = np.asarray(Image.open(f).convert("L"), dtype=int)
        half = im.shape[1] // 2
        assert abs(im[:, :half - 2].mean() - 128) < 10 and im[:, half + 2:].mean() > 240
    assert all("masked (modern additions) 0,0,30,40" in s for s in out["sources"])


def test_image_cache_serves_crops_and_manifest_when_library_is_offline(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path / "cache"))
    assert iiif.cache_dir() == tmp_path / "cache"
    m = {"sequences": [{"canvases": [{"label": "1r", "width": 40, "height": 20, "images": [{"resource": {
        "@id": "https://img.example/iiif/a/full/full/0/default.jpg"}}]}]}]}
    monkeypatch.setattr(iiif, "get", lambda url, **kw: json.dumps(m).encode())
    assert iiif.manifest("F-test") == m  # saved for later
    cs = iiif.canvases("F-test")
    out = tmp_path / "out"
    calls = []
    monkeypatch.setattr(iiif, "fetch", lambda url, path: calls.append(url) or 0)
    iiif.run("F-test", cs, "crop", [], {"scale": "1"}, [str(out), "0,0,20,10"])
    assert len(calls) == 1  # not cached yet: asked the library
    monkeypatch.setattr(iiif, "fetch", lambda url, path: Image.new("RGB", (40, 20), "white").save(path) or 1)
    iiif.run("F-test", cs, "cache", [], {}, [])
    assert (tmp_path / "cache" / "F-test" / "canvas-0-w40.jpg").exists()

    def offline(url, **kw):
        raise OSError("library offline")
    monkeypatch.setattr(iiif, "get", offline)
    monkeypatch.setattr(iiif, "fetch", lambda url, path: pytest.fail("fetched despite the cache"))
    cs = iiif.canvases("F-test")  # manifest from the cache
    iiif.run("F-test", cs, "crop", [], {"scale": "2"}, [str(out), "0,0,20,10"])
    with Image.open(out / "F-test_c0_0_0_20x10.jpg") as im:
        assert im.size == (40, 20)


def _capping_server(monkeypatch, iiif, size=(2500, 1300), cap=1500, regions=True):
    """A library that answers whole-image requests at most `cap` px wide and regions at native size
    (BnF's gateway). Returns the list of requested addresses; each pixel's red value encodes its
    column so that a stitched image can be checked against the original."""
    Image = pytest.importorskip("PIL.Image")
    import io
    import re
    import time
    whole = Image.linear_gradient("L").resize(size).convert("RGB")
    calls = []

    def jpeg(im):
        out = io.BytesIO()
        im.save(out, "JPEG", quality=95)
        return out.getvalue()

    def get(url, **kw):
        calls.append(url)
        if url.endswith("/info.json"):
            return json.dumps({"width": size[0], "height": size[1]}).encode()
        full = re.search(r"/full/(\d+),/0/default\.jpg$", url)
        if full:
            w = min(int(full.group(1)), cap, size[0])
            return jpeg(whole.resize((w, round(size[1] * w / size[0]))))
        x, y, w, h, out_w = map(int, re.search(r"/(\d+),(\d+),(\d+),(\d+)/(\d+),/0/default\.jpg$", url).groups())
        tile = whole.crop((x, y, x + w, y + h))
        return jpeg(tile if regions else tile.resize((w // 2, h // 2)))

    monkeypatch.setattr(iiif, "get", get)
    monkeypatch.setattr(time, "sleep", lambda s: None)
    return calls, whole


def _one_canvas(width, height):
    return [{"label": "1r", "base": "https://img.example/iiif/a", "ext": "default.jpg", "w": width, "h": height,
             "max_scale": 1.0, "note": None, "warn": None}]


def test_jpeg_size_is_read_from_the_header_and_unknown_for_anything_else():
    Image = pytest.importorskip("PIL.Image")
    import io
    iiif = load("iiif")
    for kw in ({}, {"progressive": True}):
        out = io.BytesIO()
        Image.new("RGB", (37, 21)).save(out, "JPEG", **kw)
        assert iiif.jpeg_size(out.getvalue()) == (37, 21)
    assert iiif.jpeg_size(b"\xff\xd8https://example.org/full/7000,/0/default.jpg") is None
    assert iiif.jpeg_size(b"Status: 404 Not Found") is None and iiif.jpeg_size(b"") is None


def test_cache_rebuilds_from_native_regions_when_the_server_caps_whole_images(tmp_path, monkeypatch, capsys):
    Image = pytest.importorskip("PIL.Image")
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path))
    calls, whole = _capping_server(monkeypatch, iiif)
    cs = _one_canvas(2500, 1300)
    iiif.run("F-test", cs, "cache", [], {}, [])
    path = tmp_path / "F-test" / "canvas-0-w2500.jpg"
    with Image.open(path) as im:
        assert im.size == (2500, 1300)
        assert abs(im.getpixel((100, 1200))[0] - whole.getpixel((100, 1200))[0]) < 6, "tiles are pasted at their own place"
    regions = [c for c in calls if "/full/" not in c and not c.endswith("info.json")]
    assert len(regions) == 6 and "https://img.example/iiif/a/2048,1024,452,276/452,/0/default.jpg" in regions
    source = json.loads((tmp_path / "F-test" / "acquisition.json").read_text())["sources"][0]
    assert source["source"] == "https://img.example/iiif/a" and source["obtained"].startswith(iiif.STITCHED)
    assert "1500 px" in source["obtained"] and source["canvas"] == 0
    # A capped file left by an earlier version is found by its header: flagged by `info`, rebuilt by `cache`.
    Image.new("RGB", (1500, 780)).save(path)
    capsys.readouterr()
    iiif.run("F-test", cs, "info", [], {}, [])
    assert "the file holds only 1500x780" in capsys.readouterr().out
    iiif.run("F-test", cs, "cache", [], {}, [])
    with Image.open(path) as im:
        assert im.size == (2500, 1300)
    iiif.run("F-test", cs, "info", [], {}, [])
    assert "holds only" not in capsys.readouterr().out


def test_a_capped_image_is_refused_not_kept_when_it_cannot_be_rebuilt(tmp_path, monkeypatch, capsys):
    pytest.importorskip("PIL.Image")
    import sys
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path))
    path = tmp_path / "F-test" / "canvas-0-w2500.jpg"
    _capping_server(monkeypatch, iiif, regions=False)  # regions come back reduced too
    with pytest.raises(SystemExit):
        iiif.run("F-test", _one_canvas(2500, 1300), "cache", [], {}, [])
    assert "does not serve native regions" in capsys.readouterr().err and not path.exists()
    capped = iiif.get("https://img.example/iiif/a/full/2500,/0/default.jpg")  # rendered while Pillow is still there
    monkeypatch.setattr(iiif, "get", lambda url, **kw: b'{"width": 2500, "height": 1300}' if url.endswith("info.json") else capped)
    monkeypatch.setitem(sys.modules, "PIL", None)  # Pillow not installed
    with pytest.raises(SystemExit):
        iiif.run("F-test", _one_canvas(2500, 1300), "cache", [], {}, [])
    err = capsys.readouterr().err
    assert "needs Pillow" in err and "--group images" in err
    assert not path.exists() and not (tmp_path / "F-test" / "acquisition.json").exists()


def test_an_image_smaller_than_the_manifest_says_is_kept_with_a_warning_and_an_error_page_is_not_an_image(tmp_path, monkeypatch, capsys):
    Image = pytest.importorskip("PIL.Image")
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path))
    calls, _ = _capping_server(monkeypatch, iiif, size=(1200, 600))  # the service holds 1200 px; the manifest says 2500
    iiif.run("F-test", _one_canvas(2500, 1250), "cache", [], {}, [])
    with Image.open(tmp_path / "F-test" / "canvas-0-w2500.jpg") as im:
        assert im.size == (1200, 600)
    assert not [c for c in calls if "/full/" not in c and not c.endswith("info.json")], "nothing to stitch"
    source = json.loads((tmp_path / "F-test" / "acquisition.json").read_text())["sources"][0]
    assert "holds only 1200x600" in source["warning"] and "obtained" not in source
    monkeypatch.setattr(iiif, "get", lambda url, **kw: b"Status: 404 Not Found")
    with pytest.raises(SystemExit):
        iiif.run("F-other", _one_canvas(2500, 1250), "cache", [], {}, [])
    assert "did not send a JPEG" in capsys.readouterr().err and not (tmp_path / "F-other" / "canvas-0-w2500.jpg").exists()


def test_cache_adds_sources_by_canvas_number_and_keeps_what_acquisition_json_holds(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path))
    folder = tmp_path / "F-test"
    folder.mkdir()
    cs = [dict(_one_canvas(40, 20)[0], label=str(i), base=f"https://img.example/iiif/{i}") for i in range(5)]
    cs[2]["note"] = "FAULT: the manifest gives this canvas the same image as canvas 0"
    first = {"canvas": 0, "label": "0", "source": "https://img.example/iiif/0/full/40,/0/default.jpg", "kept": True}
    errors = [{"canvas": 2, "error": cs[2]["note"]}]
    (folder / "acquisition.json").write_text(json.dumps({"fragment": "F-test", "manifest": "m", "sources": [first], "errors": errors}))
    Image.new("RGB", (40, 20)).save(folder / "canvas-0-w40.jpg")
    Image.new("RGB", (40, 20)).save(folder / "canvas-1-w40.jpg")  # cached earlier, never recorded
    monkeypatch.setattr(iiif, "fetch", lambda url, path: Image.new("RGB", (40, 20)).save(path) or 1)
    iiif.run("F-test", cs, "cache", [], {"canvas": "3"}, [])  # one canvas only
    assert [s["canvas"] for s in json.loads((folder / "acquisition.json").read_text())["sources"]] == [0, 3]
    with pytest.raises(SystemExit):
        iiif.run("F-test", cs, "cache", [], {}, [])
    acq = json.loads((folder / "acquisition.json").read_text())
    assert [s["canvas"] for s in acq["sources"]] == [0, 1, 3, 4], "the faulted canvas has no entry; positions are not canvas numbers"
    assert acq["sources"][0] == first and acq["errors"] == errors and acq["manifest"] == "m"
    assert acq["sources"][1]["source"] == "https://img.example/iiif/1" and "not recorded" in acq["sources"][1]["obtained"]
    assert acq["sources"][3] == {"canvas": 4, "label": "4", "source": "https://img.example/iiif/4/full/40,/0/default.jpg",
                                 "native_width": 40, "native_height": 20, "requested_width": 40}


def test_tilepacket_finds_the_source_by_canvas_number_not_list_position(tmp_path):
    np = pytest.importorskip("numpy")
    Image = pytest.importorskip("PIL.Image")
    tp = load("tilepacket")
    iiif = load("iiif")
    folder = tmp_path / "cache" / "F-test"
    folder.mkdir(parents=True)
    Image.new("RGB", (60, 40), "white").save(folder / "canvas-0-w60.jpg")
    Image.new("RGB", (30, 20), "black").save(folder / "canvas-3-w30.jpg")  # another width of canvas 3 in the cache
    Image.new("RGB", (80, 40), "white").save(folder / "canvas-3-w80.jpg")
    (folder / "acquisition.json").write_text(json.dumps({"sources": [
        {"canvas": 0, "source": "https://example.org/zero/full/60,/0/default.jpg", "label": "1r", "requested_width": 60},
        {"canvas": 3, "source": "https://example.org/three", "label": "2v", "requested_width": 80, "obtained": iiif.STITCHED}],
        "errors": [{"canvas": 1, "error": "FAULT: same image as canvas 0"}]}))
    assert tp.image_size(str(tmp_path / "cache"), "F-test", 3) == (80, 40)
    out = tp.build("F-test", [[3, [0, 0, 1, 1], 1, 1, 0]], str(tmp_path / "cache"), str(tmp_path / "work"),
                   str(tmp_path / "packet"), 0.0, 100)
    assert all(s.startswith(f"https://example.org/three ({iiif.STITCHED}) (canvas 3, 2v)") for s in out["sources"])
    assert np.asarray(Image.open(out["files"][1])).mean() > 240, "the image the entry describes, not the other width"
    with pytest.raises(SystemExit, match="no source entry for canvas 2; cache it"):
        tp.build("F-test", [[2, [0, 0, 1, 1], 1, 1, 0]], str(tmp_path / "cache"), str(tmp_path / "w2"), str(tmp_path / "p2"), 0.0, 100)
    with pytest.raises(SystemExit, match="canvas 1 .it failed: FAULT"):
        tp.build("F-test", [[1, [0, 0, 1, 1], 1, 1, 0]], str(tmp_path / "cache"), str(tmp_path / "w3"), str(tmp_path / "p3"), 0.0, 100)


def test_file_numbers_outside_one_run_warn_of_another_records_image():
    iiif = load("iiif")
    none = [None] * 9
    # F-g33t: five canvases on files 7, 7, 50, 40, 20; the repeat is already a fault, the rest belong elsewhere.
    bases = [_exlibris(n) for n in (7, 7, 50, 40, 20)]
    notes = iiif.resolve_duplicates(bases, [(1, 1)] * 5, probe=lambda b: (0, 0))[1]
    assert notes[1].startswith("FAULT") and iiif.out_of_run(bases, notes) == [0, 2, 3, 4]
    # One stray among canvases that are in step: only the stray is named.
    assert iiif.out_of_run([_exlibris(n) for n in (11, 12, 40, 14, 15)], none) == [2]
    # Sound records: in step; in step around canvases already faulted; one run listed out of order;
    # unnumbered images before the numbered ones; nothing numbered; a single numbered canvas.
    assert iiif.out_of_run([_exlibris(n) for n in (48, 49, 50, 51, 52)], none) == []
    faulted = [None, None, "FAULT: same image as canvas 0", "FAULT: same image as canvas 0", None]
    assert iiif.out_of_run([_exlibris(n) for n in (1, 2, 1, 1, 5)], faulted) == []
    assert iiif.out_of_run([_exlibris(n) for n in (3, 4, 1, 2)], none) == []
    plain = ["https://lib.example/a.jp2", "https://lib.example/b.jp2"]
    assert iiif.out_of_run(plain + [_exlibris(n) for n in (1, 2, 3)], none) == []
    assert iiif.out_of_run(plain, none) == [] and iiif.out_of_run(plain + [_exlibris(9)], none) == []


def test_info_warns_without_refusing_and_compares_declared_with_served_sizes(tmp_path, monkeypatch, capsys):
    iiif = load("iiif")
    monkeypatch.setenv("FRAGMENTARIUM_IMAGE_DIR", str(tmp_path))
    numbers, declared = (7, 7, 50, 40, 20), [(1617, 2494), (3445, 2497), (3456, 2503), (3663, 2475), (1896, 2494)]
    m = {"sequences": [{"canvases": [{"label": f"c{i}", "width": w, "height": h, "images": [{"resource": {
        "@id": "https://adore.ugent.be/x", "service": {"@id": _exlibris(n)}}}]} for i, (n, (w, h)) in enumerate(zip(numbers, declared))]}]}

    def no_probe(base):
        raise AssertionError("judging the numbers needs no request")
    cs = iiif.canvases_of(m, probe=no_probe)
    assert [bool(c["warn"]) for c in cs] == [True, False, True, True, True]
    assert all(iiif.usable(i, c) for i, c in enumerate(cs) if i != 1), "a warning does not stop fetching"
    served = {7: (2925, 2494), 50: (3456, 2503), 40: (3000, 2000), 20: (3100, 2100)}
    monkeypatch.setattr(iiif, "image_size", lambda base: served[iiif._numbered(base)[0]])
    capsys.readouterr()
    iiif.run("F-test", cs, "info", [], {}, [])
    out = capsys.readouterr().out
    assert "WARNING" in out and "canvases 0, 2, 3, 4 may show another record's image" in out
    assert "canvas 0: the manifest declares 1617x2494 but the image served is 2925x2494: they disagree" in out
    assert "canvas 2: the manifest's size 3456x2503 agrees with the image served" in out
    sound = iiif.canvases_of({"sequences": [{"canvases": m["sequences"][0]["canvases"][2:3] * 1}]}, probe=no_probe)
    iiif.run("F-test", sound, "info", [], {}, [])
    assert "WARNING" not in capsys.readouterr().out
