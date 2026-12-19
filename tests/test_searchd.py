"""Exercise launch and reuse on loopback without querying an upstream service."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import subprocess
import sys
import threading
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import search
import searchd
import start_searchd


def test_concurrent_start_cleans_up_only_our_child(monkeypatch):
    winner = dict(searchd.health(), pid=123)
    child = Mock(pid=456)
    child.poll.return_value = None
    monkeypatch.setattr(start_searchd, "probe", Mock(side_effect=[None, winner]))
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=child))
    assert start_searchd.ensure(8790) == dict(winner, started=False)
    child.terminate.assert_called_once_with()
    child.wait.assert_called_once_with()


def test_real_launch_reuses_service_and_preserves_capabilities(monkeypatch):
    monkeypatch.delenv("GOOGLE_BOOKS_API_KEY", raising=False)
    monkeypatch.setattr(searchd, "KEY", None)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    # Keep the actual process handle for cleanup, independent of what /health says.
    children = []
    popen = subprocess.Popen

    def track(*args, **kwargs):
        children.append(popen(*args, **kwargs))
        return children[-1]

    monkeypatch.setattr(subprocess, "Popen", track)
    try:
        info = start_searchd.ensure(port)
        assert info["started"] and info["pid"] == children[0].pid
        assert start_searchd.ensure(port) == dict(info, started=False)
        monkeypatch.setattr(searchd, "KEY", "requested")
        with pytest.raises(ValueError, match="Google Books"):
            start_searchd.ensure(port)
        assert len(children) == 1 and children[0].poll() is None
    finally:
        for child in children:
            child.terminate()
            child.wait(timeout=5)


def test_refuse_other_listeners_and_use_selected_client_port(monkeypatch):
    health = {"ok": True, "google_books_key": True}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/health":
                result = health
            else:
                result = {"query": "test", "hits": [], "path": self.path}
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())

    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: pytest.fail("started on occupied port"))
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        port = server.server_port
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with pytest.raises(ValueError, match="unrecognized"):
                start_searchd.ensure(port)
            health.update(searchd.health(), version="older")
            with pytest.raises(ValueError, match="different searchd version"):
                start_searchd.ensure(port)
            assert search.search("cc", "test", index="s", port=port)["path"] == "/cc?q=test&index=s"
        finally:
            server.shutdown()
            thread.join()
