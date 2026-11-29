"""Image packet reuse must never misstate source bytes or resolution."""
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import acquire_batch


def fake_library(monkeypatch):
    calls = []
    manifest = {'sequences': [{'canvases': [{'images': [{'resource': {
        '@id': 'https://example.org/image/full/full/0/default.jpg',
        'service': {'@id': 'https://example.org/image'},
    }}]}]}]}

    def fetch(url, path):
        calls.append(url)
        if path.exists():
            return path.read_bytes()
        if url.endswith('manifest.json'):
            data = json.dumps(manifest).encode()
        elif url.endswith('info.json'):
            data = json.dumps({'width': 7000, 'height': 9000}).encode()
        else:
            # Deterministic bytes stand in for two differently sized JPEGs.
            data = b'\xff\xd8' + url.encode()
        path.write_bytes(data)
        return data

    monkeypatch.setattr(acquire_batch, 'fetch', fetch)
    return calls


def test_native_request_does_not_reuse_cached_overview(tmp_path, monkeypatch):
    calls = fake_library(monkeypatch)
    dest = tmp_path / 'images'
    acquire_batch.acquire('F-test', dest, tmp_path / 'overview', 1, max_width=5000)
    result = acquire_batch.acquire('F-test', dest, tmp_path / 'native', 1)
    assert result['sources'][0]['requested_width'] == 7000
    packet = tmp_path / 'native/packet-01/image-001.jpg'
    assert b'/full/7000,/' in packet.read_bytes()
    assert any('/full/7000,/' in call for call in calls)


def test_changed_sources_cannot_relabel_existing_packet(tmp_path, monkeypatch):
    fake_library(monkeypatch)
    dest, packets = tmp_path / 'images', tmp_path / 'packets'
    acquire_batch.acquire('F-test', dest, packets, 1, max_width=5000)
    original = (dest / 'F-test/acquisition.json').read_bytes()
    with pytest.raises(ValueError, match='different images'):
        acquire_batch.acquire('F-test', dest, packets, 1)
    assert (dest / 'F-test/acquisition.json').read_bytes() == original
    assert b'/full/5000,/' in (packets / 'packet-01/image-001.jpg').read_bytes()


def test_canvas_with_another_canvas_image_is_an_error_not_a_download(tmp_path, monkeypatch):
    resource = {'@id': 'https://example.org/one/full/full/0/default.jpg', 'service': {'@id': 'https://example.org/one'}}
    manifest = {'sequences': [{'canvases': [
        {'label': 'recto', 'width': 7000, 'height': 9000, 'images': [{'resource': resource}]},
        {'label': 'verso', 'width': 7000, 'height': 9000, 'images': [{'resource': resource}]}]}]}

    def fetch(url, path):
        if url.endswith('manifest.json'):
            data = json.dumps(manifest).encode()
        elif url.endswith('info.json'):
            data = json.dumps({'width': 7000, 'height': 9000}).encode()
        else:
            data = b'\xff\xd8' + url.encode()
        path.write_bytes(data)
        return data

    monkeypatch.setattr(acquire_batch, 'fetch', fetch)
    result = acquire_batch.acquire('F-test', tmp_path / 'images', tmp_path / 'packets', 1)
    assert [s['canvas'] for s in result['sources']] == [0]
    assert result['errors'][0]['canvas'] == 1 and 'same image as canvas 0' in result['errors'][0]['error']
    assert not (tmp_path / 'images/F-test/canvas-1-w7000.jpg').exists()


def test_cache_can_be_built_without_whole_image_packets(tmp_path, monkeypatch):
    fake_library(monkeypatch)
    result = acquire_batch.acquire('F-test', tmp_path / 'images', None, 1)
    assert 'packet' not in result and result['sources'][0]['requested_width'] == 7000
    assert (tmp_path / 'images/F-test/acquisition.json').exists()


def _jpeg(size, colour='white'):
    Image = pytest.importorskip('PIL.Image')
    import io
    out = io.BytesIO()
    Image.new('RGB', size, colour).save(out, 'JPEG')
    return out.getvalue()


def test_capped_whole_image_is_rebuilt_from_regions_and_the_source_says_so(tmp_path, monkeypatch):
    Image = pytest.importorskip('PIL.Image')
    import re
    import time
    manifest = {'sequences': [{'canvases': [{'label': '49r', 'width': 2500, 'height': 1300, 'images': [{'resource': {
        '@id': 'https://example.org/image/full/full/0/default.jpg'}}]}]}]}

    def fetch(url, path):
        if path.exists():
            return path.read_bytes()
        data = (json.dumps(manifest).encode() if url.endswith('manifest.json')
                else json.dumps({'width': 2500, 'height': 1300}).encode() if url.endswith('info.json')
                else _jpeg((1500, 780)) if '/full/' in url else b'<html>record page</html>')
        path.write_bytes(data)
        return data

    def region(url, **kw):
        x, y, w, h = map(int, re.search(r'/(\d+),(\d+),(\d+),(\d+)/', url).groups())
        return _jpeg((w, h))

    monkeypatch.setattr(acquire_batch, 'fetch', fetch)
    monkeypatch.setattr(acquire_batch.iiif, 'get', region)
    monkeypatch.setattr(time, 'sleep', lambda s: None)
    result = acquire_batch.acquire('F-test', tmp_path / 'images', None, 1)
    source = result['sources'][0]
    assert source['source'] == 'https://example.org/image' and source['obtained'].startswith(acquire_batch.iiif.STITCHED)
    assert not result['errors'] and 'warnings' not in result
    with Image.open(tmp_path / 'images/F-test/canvas-0-w2500.jpg') as im:
        assert im.size == (2500, 1300)
    again = acquire_batch.acquire('F-test', tmp_path / 'images', None, 1)
    assert again['sources'] == result['sources'], 'a rerun over the stitched file must not relabel it as one request'
    reduced = acquire_batch.acquire('F-test', tmp_path / 'reduced', None, 1, max_width=2000)  # above the cap, below native
    assert 'reduced to 2000 px wide' in reduced['sources'][0]['obtained']
    with Image.open(tmp_path / 'reduced/F-test/canvas-0-w2000.jpg') as im:
        assert im.size == (2000, 1040)

    def no_regions(url, **kw):
        raise OSError('regions refused')
    monkeypatch.setattr(acquire_batch.iiif, 'get', no_regions)
    result = acquire_batch.acquire('F-test', tmp_path / 'other', None, 1)
    assert not result['sources'] and 'regions refused' in result['errors'][0]['error']
    assert not (tmp_path / 'other/F-test/canvas-0-w2500.jpg').exists(), 'no reduced image under a native name'


def test_rerun_keeps_sources_of_canvases_cached_later_and_warns_of_another_records_image(tmp_path, monkeypatch, capsys):
    import base64, urllib.parse

    def service(number):
        token = json.dumps({'key': f'INST/storage/aa/9100_2017_{number:04d}_MA.jpg'}).encode()
        return 'https://img.example/iiif/2/' + urllib.parse.quote(base64.b64encode(token).decode(), safe='')
    manifest = {'sequences': [{'canvases': [
        {'label': str(i), 'width': 1617, 'height': 2494, 'images': [{'resource': {
            '@id': 'https://adore.ugent.be/x', 'service': {'@id': service(n)}}}]} for i, n in enumerate((7, 50, 40))]}]}

    def fetch(url, path):
        data = (json.dumps(manifest).encode() if url.endswith('manifest.json')
                else json.dumps({'width': 2925, 'height': 2494}).encode() if url.endswith('info.json')
                else b'\xff\xd8' + url.encode())
        path.write_bytes(data)
        return data

    monkeypatch.setattr(acquire_batch, 'fetch', fetch)
    dest = tmp_path / 'images'
    acquire_batch.acquire('F-test', dest, None, 1, count=3)
    capsys.readouterr()
    result = acquire_batch.acquire('F-test', dest, None, 1, count=2)
    assert [s['canvas'] for s in result['sources']] == [0, 1, 2], 'canvas 2 was not fetched this time but stays recorded'
    assert not result['errors'], 'a warning is not an error'
    warnings = {w['canvas']: w['warning'] for w in result['warnings']}
    assert set(warnings) == {0, 1, 2} and "may show another record's image" in warnings[2]
    assert 'declares 1617x2494 but the image served is 2925x2494' in warnings[0]
    assert json.loads((dest / 'F-test/acquisition.json').read_text())['warnings'] == result['warnings']
    assert 'F-test canvas 0: WARNING' in capsys.readouterr().out
