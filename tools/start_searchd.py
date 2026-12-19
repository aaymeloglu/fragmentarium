"""Reuse a compatible local searchd or start a new one in the background."""

import argparse
from http.client import HTTPConnection, HTTPException
import json
from pathlib import Path
import subprocess
import sys
import time

import searchd


def probe(port):
    """Only a refused connection means the port is available. Never follow redirects."""
    conn = HTTPConnection("127.0.0.1", port, timeout=2)
    try:
        conn.request("GET", "/health")
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"health check returned HTTP {response.status}")
        info = json.loads(response.read(4096))
    except ConnectionRefusedError:
        return None
    finally:
        conn.close()
    if (not isinstance(info, dict) or info.get("ok") is not True
            or info.get("service") != "fragmentarium-searchd"
            or info.get("version") != searchd.VERSION
            or type(info.get("pid")) is not int
            or type(info.get("google_books_key")) is not bool):
        raise ValueError("unrecognized service or different searchd version")
    if searchd.KEY and not info["google_books_key"]:
        raise ValueError("running searchd lacks Google Books access")
    return {key: info[key] for key in searchd.health()}


def ensure(port):
    info = probe(port)
    if info:
        return dict(info, started=False)
    child = subprocess.Popen(
        [sys.executable, str(Path(searchd.__file__).resolve()), "--port", str(port)],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    started = False
    try:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            info = probe(port)
            if info:
                # Another launcher may have won the bind race.
                started = info["pid"] == child.pid
                return dict(info, started=started)
            if child.poll() is not None:
                raise RuntimeError(f"searchd exited during startup (status {child.returncode})")
            time.sleep(0.1)
        raise TimeoutError("searchd did not become healthy")
    finally:
        # Only this invocation's own child can be stopped, never a reported PID.
        if not started and child.poll() is None:
            child.terminate()
            child.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8790)
    port = parser.parse_args().port
    if not 1 <= port <= 65535:
        parser.error("port must be between 1 and 65535")
    try:
        print(json.dumps(ensure(port)))
    except (OSError, HTTPException, ValueError, RuntimeError) as exc:
        sys.exit(f"Cannot use 127.0.0.1:{port} ({exc}). Leave existing services running and try another --port.")


if __name__ == "__main__":
    main()
