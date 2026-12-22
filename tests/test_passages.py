"""The side-by-side passage: source addresses, crop addresses and the checks on a stored pair."""
import json
from pathlib import Path
import sys
import urllib.error

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import passages

LEAF = "https://fragmentarium.ms/loris/F-aaaa/1r.jpg"


@pytest.fixture
def library(monkeypatch):
    """Answer requests from a table; anything else is a 400, as a IIIF server gives for a bad size."""
    pages = {}

    def fetch(url):
        if url not in pages:
            raise urllib.error.HTTPError(url, 400, "no", {}, None)
        return pages[url]
    monkeypatch.setattr(passages, "fetch", fetch)
    return pages


def test_source_base_reads_viewer_links_and_image_addresses(library):
    assert passages.source_base("https://www.digitale-sammlungen.de/en/view/bsb11105435?page=813") == \
        "https://api.digitale-sammlungen.de/iiif/image/v2/bsb11105435_00813"
    assert passages.source_base("https://gallica.bnf.fr/ark:/12148/btv1b10037414q/f196.item") == \
        "https://openapi.bnf.fr/iiif/image/v3/ark:/12148/btv1b10037414q/f196"
    assert passages.source_base(LEAF + "/1,2,3,4/full/0/default.jpg") == LEAF
    library["https://x.org/m.json"] = json.dumps(
        {"sequences": [{"canvases": [{"images": [{"resource": {"service": {"@id": "https://x.org/iiif/p1"}}}]}]}]})
    assert passages.source_base("https://x.org/m.json#0") == "https://x.org/iiif/p1"
    with pytest.raises(ValueError):
        passages.source_base("https://books.google.com/books?id=x&pg=PA1")


def test_archive_pages_follow_the_reader_not_the_file_number(library):
    library["https://archive.org/metadata/b"] = json.dumps({"server": "ia1", "dir": "/1/items/b"})
    leaf = {"uri": "https://ia1/i.php?zip=/1/items/b/b_jp2.zip&file=b_jp2/b_0008.jp2&id=b", "pageNum": 5}
    library["https://ia1/BookReader/BookReaderJSIA.php?id=b&itemPath=%2F1%2Fitems%2Fb&server=ia1&format=json&subPrefix=b"] = \
        json.dumps({"data": {"brOptions": {"data": [[{"uri": "", "pageNum": None}], [leaf]]}}})
    wanted = "https://iiif.archive.org/image/iiif/3/b%2Fb_jp2.zip%2Fb_jp2%2Fb_0008.jp2"
    assert passages.source_base("https://archive.org/details/b/page/n1/mode/1up") == wanted
    assert passages.source_base("https://archive.org/details/b/page/5") == wanted


def test_crops_use_a_size_the_library_serves(library):
    library[LEAF + "/0,0,2400,600/1200,/0/default.jpg"] = b"\xff\xd8"
    library[LEAF + "/0,0,900,300/full/90/default.jpg"] = b"\xff\xd8"
    assert passages.crop_url(LEAF, [0, 0, 2400, 600]).endswith("/1200,/0/default.jpg")
    assert passages.crop_url(LEAF, [0, 0, 900, 300], 90).endswith("/full/90/default.jpg")
    with pytest.raises(ValueError):
        passages.crop_url(LEAF, [5, 5, 5, 5])


def test_faults_catch_words_the_report_does_not_have():
    def side(words, image=LEAF + "/0,0,900,300/full/0/default.jpg"):
        return {"image": image, "link": "https://x.org/1", "caption": "Fragment, 1r", "words": words}
    pair = {"language": "la", "leaf": side("dominus dixit … ad me"), "source": side("Dominus dixit ad me")}
    report = "| **dominus** \\| dixit | then `ad me` |"
    assert not passages.faults({"passages": pair}, report)
    assert passages.faults({"passages": dict(pair, leaf=side("dominus dicit"))}, report)
    assert passages.faults({"passages": dict(pair, language="xx")}, report)
    assert passages.faults({"passages": dict(pair, extra="x")}, report)
    assert passages.faults({"passages": dict(pair, source=side("x", "https://x.org/whole.jpg"))}, report)
    assert passages.faults({"passages": dict(pair, title="a — b")}, report)
