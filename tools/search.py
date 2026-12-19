"""Read the local search service or show saved CoMMA leads.

    uv run python tools/search.py cc '"in principio"' --index s
    uv run python tools/search.py gb '"in principio"' --cache scratch/search
    uv run python tools/search.py ia '"in principio"'
    uv run python tools/search.py comma results.json MPO4340
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlencode
from urllib.request import urlopen

from comma import query_summary


def search(service, query, index="p", cache=None, port=8790):
    params = {"q": query}
    if service == "cc":
        params["index"] = index
    url = f"http://127.0.0.1:{port}/{service}?" + urlencode(params)
    if cache:
        path = cache / (hashlib.sha256(url.encode()).hexdigest() + ".json")
        if path.exists():
            return json.loads(path.read_bytes())
    with urlopen(url, timeout=120) as response:
        result = json.load(response)
    if "error" in result:
        raise ValueError(result["error"])
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=cache) as directory:
            staged = Path(directory) / path.name
            staged.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            staged.replace(path)
    return result


def show(result, limit):
    print(result["query"], result.get("totalItems", result.get("total")))
    for hit in result["hits"][:limit]:
        label = [hit.get(k) for k in ("id", "identifier", "title", "author", "work")]
        print(" · ".join(str(s) for s in label if s))
        text = hit.get("text") or hit.get("snippet") or " ".join(hit.get("highlights") or [])
        print(re.sub("<[^>]*>", "", text))


def leads(path, fragments, limit):
    data = json.loads(path.read_bytes())
    if not data["complete"] and data.get("chunks") != [0, 0]:
        print("Incomplete search. Missing hits are inconclusive.", file=sys.stderr)
    missing = set(fragments) - {q["fragment"] for q in data["queries"]}
    if missing:
        raise ValueError(f"No query for {sorted(missing)}")
    for query in data["queries"]:
        if fragments and query["fragment"] not in fragments:
            continue
        if "status" in query:
            print(query_summary(query, data["settings"]["min_hits"]))
        else:  # Older searches recorded distinct words only.
            print(query["fragment"], query["searched_words"], "distinct words searched")
        for hit in query["hits"][:limit]:
            print(hit["shelfmark"], "margin", hit["margin"], "offset", hit["offset"])
            if fragments:
                print(hit["manifest"], hit["pages"], hit["position"])
                print(hit["excerpt"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("service", choices=("cc", "gb", "ia", "comma"))
    parser.add_argument("queries", nargs="+", help="search terms, or a CoMMA JSON file and optional fragment IDs")
    parser.add_argument("--index", choices=("s", "p"), default="p")
    parser.add_argument("--port", type=int, default=8790, help="local searchd port")
    parser.add_argument("--cache", type=Path, help="optional directory for successful searchd responses")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    try:
        if args.service == "comma":
            leads(Path(args.queries[0]), args.queries[1:], args.limit)
        else:
            for query in args.queries:
                show(search(args.service, query, args.index, args.cache, args.port), args.limit)
    except (KeyError, OSError, ValueError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
