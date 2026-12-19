import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import comma
import search

ROOT = Path(__file__).resolve().parents[1]

# Semi-diplomatic HTR as CoMMA prints it: MUFI signs, combining tildes, no expansion.
WITNESS = ('Alii dicunt et melius quod sufficit auditorẽ impetrare infra constitucionis tempus. '
           '¶S pone ꝙ aꝑꝑet auditorẽ impetratu esse s non constat ꝙ ꝑ pͥncipalez aut ꝑ ꝓcuratore '
           'fuit obtentus. minquid sufficit. expͥmitur ad cuius instancia sit datus auditor. s simplr dr '
           'mandat dñs ppͣ magro bernardo hyspano ꝙ causam que u̾titur inter tales suꝑ tali re audiat et '
           'diffiniat si aũt solus appellatus est presens')
SCRAMBLED = ('diffiniat tales auditor datus instancia obtentus procuratore principalem constat '
             'impetratum auditorem apparet pone hyspano magistro mandat audiat')
UNRELATED = ('In principio erat uerbum et uerbum erat apud deum et deus erat uerbum. Beatus uir qui non '
             'abiit in consilio impiorum et in uia peccatorum non stetit')
QUERY = [{'fragment': 'F-test', 'passages': [
    {'text': 'sed pone quod apparet auditorem impetratum esse sed non'},
    {'text': 'constat per principalem an per procuratorem fuit obtentus'},
    {'text': 'ad cuius instanciam sit datus auditor'},
    {'text': 'mandat dominus papa magistro'},
    {'text': 'vertitur inter tales super tali re audiat et diffiniat'}]}]


def corpus(root, monkeypatch, docs):
    root.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps({'shelfmark': s, 'iiif_manifest': f'https://example.org/{i}/manifest.json',
                         'pages': 10, 'text': t}, ensure_ascii=False) for i, (s, t) in enumerate(docs)]
    data = ('\n'.join(lines) + '\n').encode()
    (root / 'parts_0000.jsonl').write_bytes(data)
    monkeypatch.setattr(comma, 'PARTS', {'parts_0000.jsonl': (len(data), hashlib.sha256(data).hexdigest())})
    monkeypatch.setattr(comma, 'MAX_RATE', 1.0)      # a toy corpus has no rare words by global rates
    return data


def test_htr_tokens_are_normalised_with_abbreviation_flags():
    assert comma.norm_token('auditorẽ') == ('auditore', True)
    assert comma.norm_token('ꝓcuratore') == ('procuratore', True)
    assert comma.norm_token('Vir') == ('uir', False)
    assert comma.norm_word('Iustitiæ') == 'iustitiae'
    assert comma.norm_word('ꝑ') == 'per'


def test_match_kinds_and_their_weights():
    lookup = comma.build_lookup([{'fragment': 'q', 'words': ['pestilentie', 'auditorem', 'procuratorem']}],
                                {'tokens': 10 ** 9, 'counts': {}})
    assert comma.match('pestilentie', False, lookup) == (((0, 0),), 1.0)
    assert comma.match('pestilentide', False, lookup)[1] == 0.8      # one extra letter
    assert comma.match('pestilentic', False, lookup)[1] == 0.8       # one wrong letter
    assert comma.match('auditore', True, lookup) == (((0, 1),), 0.6)  # abbreviated: prefix
    assert comma.match('auditore', False, lookup)[0] == ((0, 1),)    # unabbreviated: one letter short
    assert comma.match('procur', False, lookup) == (None, 0)          # a bare prefix needs a sign
    assert comma.match('qua', True, lookup)[0] is None


def test_common_and_stop_words_are_not_searched():
    lookup = comma.build_lookup([{'fragment': 'q', 'words': ['quod', 'secundum', 'diffiniat']}],
                                {'tokens': 10 ** 6, 'counts': {'secundum': 5000, 'diffiniat': 2}})
    assert set(lookup['weight']) == {'diffiniat'}


def test_chain_keeps_query_order():
    hits = [(0, 2, 1.0, 0, 1), (1, 0, 1.0, 2, 3), (2, 1, 1.0, 4, 5), (3, 3, 1.0, 6, 7)]
    score, chain = comma.best_chain(hits, [1, 1, 1, 1])
    assert score == 3 and [h[1] for h in chain] == [0, 1, 3]


def test_preflight_uses_search_filters_and_counts_positions(tmp_path, monkeypatch, capsys):
    corpus(tmp_path, monkeypatch, [('A', WITNESS)])
    comma.build_index(tmp_path, workers=1, log=lambda *a: None)
    monkeypatch.setattr(comma, 'MAX_RATE', 5e-5)
    (tmp_path / 'frequencies.json').write_text(json.dumps(
        {'tokens': 100000, 'counts': {'secundum': 6, 'uirgo': 5}}))
    monkeypatch.setattr(comma, 'search_lock', lambda *a: pytest.fail('preflight took the search lock'))
    args = ['comma.py', '--dir', str(tmp_path), 'search', '--preflight', '--passage',
            'quod virgo et lux secundum VIRGO diffiniat', '--passage', 'mandat']
    monkeypatch.setattr(sys, 'argv', args + ['--json'])
    comma.main()
    result = json.loads(capsys.readouterr().out)
    assert result['preflight'] and result['chunks'] == [0, 0] and not result['complete']
    row, = result['queries']
    assert row['retained_words'] == ['uirgo', 'uirgo', 'diffiniat', 'mandat']
    assert row['searchable_positions'] == 4 and row['searched_words'] == 3
    assert row['status'] == 'ready'
    monkeypatch.setattr(sys, 'argv', args + ['--min-hits', '5'])
    comma.main()
    assert 'Insufficient input (minimum 5)' in capsys.readouterr().out


def test_no_scan_for_insufficient_or_empty_input(tmp_path, monkeypatch, capsys):
    corpus(tmp_path, monkeypatch, [('A', WITNESS)])
    comma.build_index(tmp_path, workers=1, log=lambda *a: None)
    monkeypatch.setattr(comma, 'search_lock', lambda *a: pytest.fail('nothing to scan'))
    monkeypatch.setattr(sys, 'argv', ['comma.py', '--dir', str(tmp_path), 'search',
                                      '--passage', 'слово', '--json'])
    comma.main()
    captured = capsys.readouterr()
    assert 'No Latin letters' in captured.err
    result = json.loads(captured.out)
    assert not result['complete'] and result['documents'] == 0 and result['chunks'] == [0, 0]
    row, = result['queries']
    assert row['status'] == 'insufficient_input' and row['null_top_score'] is None
    path = tmp_path / 'result.json'
    path.write_text(captured.out)
    search.leads(path, [], 1)
    saved = capsys.readouterr()
    assert 'Insufficient input' in saved.out and not saved.err
    with pytest.raises(SystemExit, match='No usable queries'):
        comma.search(tmp_path, [])


def test_mixed_batch_warns_before_scan_and_distinguishes_no_hits(tmp_path, monkeypatch, capsys):
    corpus(tmp_path, monkeypatch, [('Reims 708', WITNESS)])
    comma.build_index(tmp_path, workers=1, log=lambda *a: None)
    queries = (comma.load_queries(fragment='empty', passages=['слово'])
               + comma.load_queries(fragment='short', passages=['quod auditorem principalem constat'])
               + comma.load_queries(fragment='match', passages=[p['text'] for p in QUERY[0]['passages']])
               + comma.load_queries(fragment='miss', passages=[UNRELATED]))
    original_scan = comma.scan

    def check_warning(*args):
        warning = capsys.readouterr().err
        assert 'short: 3 searchable positions' in warning and 'Try another passage' in warning
        # Empty inputs used to disappear before the lookup. Keep the original
        # query numbers and seeded controls even when reporting those inputs.
        assert args[3]['words'] == [q['words'] for q in comma.with_nulls(queries[1:])]
        return original_scan(*args)

    monkeypatch.setattr(comma, 'scan', check_warning)
    result = comma.search(tmp_path, queries, workers=1, chunks=1)
    assert result['complete'] and result['documents'] == 1
    empty, short, match, miss = result['queries']
    assert empty['status'] == 'insufficient_input' and empty['words'] == 0
    assert short['status'] == 'insufficient_input' and short['hits'] == []
    assert match['status'] == 'hits' and match['hits'][0]['shelfmark'] == 'Reims 708'
    assert miss['status'] == 'no_hits' and miss['hits'] == []
    path = tmp_path / 'result.json'
    path.write_text(json.dumps(result))
    search.leads(path, [], 1)
    output = capsys.readouterr().out
    assert 'Insufficient input' in output and output.count('Completed with no hits') == 1


def test_search_finds_abbreviated_witness_above_shuffled_null(tmp_path, monkeypatch):
    root = tmp_path / 'comma'
    corpus(root, monkeypatch, [('Reims 708', WITNESS), ('Scrambled', SCRAMBLED), ('Psalter', UNRELATED)])
    comma.build_index(root, workers=1, log=lambda *a, **k: None)
    assert comma.status(root)['state'] == 'installed'
    result = comma.search(root, comma.load_queries(passages=[p['text'] for p in QUERY[0]['passages']]),
                          workers=1, chunks=2, log=lambda *a, **k: None)
    hits = result['queries'][0]['hits']
    assert hits[0]['shelfmark'] == 'Reims 708'
    assert hits[0]['chain'] >= 12 and hits[0]['margin'] > 3
    assert all(h['shelfmark'] != 'Psalter' for h in hits)
    scrambled = [h for h in hits if h['shelfmark'] == 'Scrambled']
    assert not scrambled or scrambled[0]['chain'] < hits[0]['chain'] / 2
    found = comma.context(root, 'Reims 708', find='hyspano')[0]['found']
    assert found and 'hyspano' in comma.context(root, 'Reims 708', found[0], before=0, after=7)[0]['text']


@pytest.mark.skipif(comma.fcntl is None, reason='no file locks on this platform')
def test_searches_take_turns_and_a_timed_out_search_says_it_is_incomplete(tmp_path, monkeypatch):
    root = tmp_path / 'comma'
    corpus(root, monkeypatch, [('Reims 708', WITNESS), ('Psalter', UNRELATED)])
    comma.build_index(root, workers=1, log=lambda *a, **k: None)
    queries = comma.load_queries(passages=[p['text'] for p in QUERY[0]['passages']])
    said = []
    log = lambda *a, **k: said.append(' '.join(map(str, a)))
    with open(root / 'search.lock', 'a+') as other:  # another search holds the lock
        comma.fcntl.flock(other, comma.fcntl.LOCK_EX)
        result = comma.search(root, queries, workers=1, chunks=2, log=log, timeout=0.3)
        comma.fcntl.flock(other, comma.fcntl.LOCK_UN)
    assert result['complete'] is False and result['chunks'] == [0, 2]
    assert result['queries'][0]['status'] == 'incomplete'
    assert result['queries'][0]['hits'] == []
    assert any('another CoMMA search' in s for s in said) and any('INCOMPLETE' in s for s in said)
    result = comma.search(root, queries, workers=1, chunks=2, log=lambda *a, **k: None, timeout=60)
    assert result['complete'] is True and result['chunks'] == [2, 2]
    assert result['queries'][0]['hits'][0]['shelfmark'] == 'Reims 708'


def test_a_pool_search_stops_at_the_time_limit(tmp_path, monkeypatch):
    root = tmp_path / 'comma'
    corpus(root, monkeypatch, [('Reims 708', WITNESS), ('Psalter', UNRELATED)])
    comma.build_index(root, workers=1, log=lambda *a, **k: None)
    queries = comma.load_queries(passages=[p['text'] for p in QUERY[0]['passages']])
    monkeypatch.setattr(comma, '_scan_task', _slow_scan)
    result = comma.search(root, queries, workers=2, chunks=2, log=lambda *a, **k: None, timeout=0.5)
    assert result['complete'] is False and result['chunks'][0] < 2


def _slow_scan(task):
    import time
    time.sleep(30)


def test_query_file_skips_unusable_records(tmp_path):
    path = tmp_path / 'q.json'
    path.write_text(json.dumps(QUERY + [{'fragment': 'F-none', 'usable': False, 'passages': [{'text': 'x y'}]}]))
    assert [q['fragment'] for q in comma.load_queries(path)] == ['F-test']
    nulls = comma.with_nulls(comma.load_queries(path))
    assert nulls[1]['fragment'] == 'F-test#null' and sorted(nulls[1]['words']) == sorted(nulls[0]['words'])


def test_install_states(tmp_path, monkeypatch):
    root = tmp_path / 'comma'
    assert comma.status(root)['state'] == 'absent'
    root.mkdir()
    (root / comma.DECLINED).write_text('no')
    assert comma.status(root)['state'] == 'declined'
    corpus(root, monkeypatch, [('A', WITNESS)])
    assert comma.status(root)['state'] == 'incomplete'
    monkeypatch.setattr(comma, 'PARTS', {**comma.PARTS, 'parts_0001.jsonl': (1, '0')})
    comma.build_index(root, workers=1, log=lambda *a, **k: None)
    assert comma.status(root)['state'] == 'partial'
    with pytest.raises(SystemExit):
        comma.search(tmp_path / 'elsewhere', [], log=lambda *a, **k: None)


class RangeHandler(BaseHTTPRequestHandler):
    body = b''

    def do_GET(self):
        start = int(self.headers.get('Range', 'bytes=0-')[6:].split('-')[0])
        self.send_response(206 if start else 200)
        self.end_headers()
        self.wfile.write(self.body[start:])

    def log_message(self, *args):
        pass


@pytest.fixture
def server():
    RangeHandler.body = os.urandom(3_000_000)
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), RangeHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{httpd.server_port}/part', RangeHandler.body
    httpd.shutdown()


def test_download_resumes_and_verifies(tmp_path, server):
    url, body = server
    target = tmp_path / 'parts_0000.jsonl'
    (tmp_path / 'parts_0000.jsonl.part').write_bytes(body[:1_000_000])
    digest = hashlib.sha256(body).hexdigest()
    assert comma.download(url, target, len(body), digest, log=lambda *a: None) == 'downloaded'
    assert target.read_bytes() == body
    assert comma.download(url, target, len(body), digest, log=lambda *a: None) == 'present'


def test_download_rejects_wrong_hash_and_leaves_nothing(tmp_path, server):
    url, body = server
    target = tmp_path / 'parts_0000.jsonl'
    with pytest.raises(ValueError, match='sha256'):
        comma.download(url, target, len(body), '0' * 64, log=lambda *a: None)
    assert not target.exists() and not (tmp_path / 'parts_0000.jsonl.part').exists()


def test_fetch_needs_explicit_consent_and_decline_is_remembered(tmp_path):
    env = {**os.environ, 'FRAGMENTARIUM_COMMA_DIR': str(tmp_path / 'c')}
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / 'tools' / 'comma.py'), *a],
                                    capture_output=True, text=True, env=env)
    refused = run('fetch')
    assert refused.returncode == 2 and '26.8 GB' in refused.stderr and 'ask first' in refused.stderr
    assert not (tmp_path / 'c').exists()
    assert run('fetch', '--parts', '6').stderr.count('2.1 GB') == 1
    assert run('decline').returncode == 0
    assert json.loads(run('status').stdout)['state'] == 'declined'
