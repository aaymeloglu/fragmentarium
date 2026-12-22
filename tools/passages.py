#!/usr/bin/env python3
"""Build and check the side-by-side passage shown at the top of a report page.

    uv run --group images python tools/passages.py leaf F-ss0e            # canvases: image base, size, viewer link
    uv run --group images python tools/passages.py leaf MPO-5301
    uv run --group images python tools/passages.py source URL             # image base and size behind a viewer link
    uv run --group images python tools/passages.py view BASE OUT.jpg [--box x,y,w,h] [--rotate 90] [--width 1500]
    uv run --group images python tools/passages.py sheet DRAFT.json OUTDIR  # fetch the crops as the page will, and draw them
    uv run --group images python tools/passages.py pair DRAFT.json F-ss0e   # check one and print it for a result file
    uv run --group images python tools/passages.py apply DRAFT.json       # check, then write `passages` into the ledgers

`source` understands archive.org, digitale-sammlungen.de, Gallica, the Vatican Library, e-codices, a direct
IIIF image address, and MANIFEST_URL#N (canvas N, from 0) for any other library. `view` draws a ruler in native
pixels along the edges, so a box can be read off the picture.

A draft maps ids to {"language", "leaf", "source"} and, where the row's own identification or note is long,
"title" and "summary". Each side has "base", "box" (native x,y,w,h), optional "rotate", "link", "caption"
and "words". CONVENTIONS.md ("Report and record format") explains the fields. At most three requests run
against one library at a time, across processes, and fetched images are cached.
"""
import argparse
import fcntl
import hashlib
import html
import io
import json
import re
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import iiif  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = {"la", "de", "nl", "fr", "it", "es", "en", "sv", "da", "grc", "he", "cu", "gmh", "nds", "dum", "fro"}
REGION = re.compile(r"https://\S+/\d+,\d+,\d+,\d+/(?:\d+,|full|max)/(?:0|90|180|270)/default\.jpg")
SITE = "https://aaymeloglu.github.io/"
CACHE = Path.home() / ".cache" / "fragmentarium" / "passages"


@contextmanager
def slot(url, slots=3):
    """Wait for one of a few places in the queue for this host."""
    CACHE.mkdir(parents=True, exist_ok=True)
    host = urllib.parse.urlsplit(url).netloc.replace(":", "_")
    files = [open(CACHE / f"{host}.{n}.lock", "w") for n in range(slots)]
    try:
        while True:
            for f in files:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    yield
                    return
                except BlockingIOError:
                    continue
            time.sleep(0.2)
    finally:
        for f in files:
            f.close()


def fetch(url, tries=3):
    """Bytes at `url` as a visitor's browser on the site would get them: site referrer, certificate checked."""
    kept = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if kept.exists():
        return kept.read_bytes()
    request = urllib.request.Request(url, headers={**iiif.UA, "Referer": SITE})
    for attempt in range(tries):
        try:
            with slot(url), urllib.request.urlopen(request, timeout=60) as answer:
                if answer.headers.get("Cross-Origin-Resource-Policy") in ("same-origin", "same-site"):
                    raise ValueError(f"the library does not let other sites show this image: {url}")
                data = answer.read()
            kept.write_bytes(data)
            return data
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError) as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError):
                # This Python may lack a root certificate that browsers have. curl checks with the system's.
                with slot(url):
                    data = subprocess.run(["curl", "-sSfL", "-m", "60", "-A", iiif.UA["User-Agent"], "-e", SITE, url],
                                          check=True, capture_output=True).stdout
                kept.write_bytes(data)
                return data
            if attempt == tries - 1:
                raise
        time.sleep(3 * (attempt + 1))


def size(base):
    info = json.loads(fetch(base + "/info.json"))
    return info["width"], info["height"]


def manifest_base(manifest, number):
    """Image base of canvas `number` (from 0) in a IIIF 2 or 3 manifest."""
    m = json.loads(fetch(manifest))
    if "sequences" in m:
        resource = m["sequences"][0]["canvases"][number]["images"][0]["resource"]
    else:
        resource = m["items"][number]["items"][0]["items"][0]["body"]
    service = resource.get("service")
    service = service[0] if isinstance(service, list) else service
    return iiif.image_base((service.get("@id") or service.get("id")).rstrip("/"))[0]


def archive_base(book, page):
    """archive.org: `page` is "n12" (position in the reader) or a printed page number."""
    m = json.loads(fetch(f"https://archive.org/metadata/{book}"))
    query = urllib.parse.urlencode({"id": book, "itemPath": m["dir"], "server": m["server"], "format": "json",
                                    "subPrefix": book})
    reader = json.loads(fetch(f"https://{m['server']}/BookReader/BookReaderJSIA.php?{query}"))["data"]["brOptions"]
    pages = [p for spread in reader["data"] for p in spread]
    if re.fullmatch(r"n\d+", page):
        found = pages[int(page[1:])]
    else:
        found = next(p for p in pages if str(p.get("pageNum")) == page)
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(found["uri"]).query)
    inside = q["zip"][0].split(f"/items/{book}/", 1)[1]
    return "https://iiif.archive.org/image/iiif/3/" + urllib.parse.quote(f"{book}/{inside}/{q['file'][0]}", safe="")


def source_base(url):
    """Image base behind a viewer link or image address."""
    if m := re.search(r"archive\.org/details/([^/?#]+)/page/(n?\d+)", url):
        return archive_base(m[1], m[2])
    if m := re.search(r"digitale-sammlungen\.de/(?:\w\w/)?(?:view|details)/(bsb\d+)\?(?:.*&)?page=(\d+)", url):
        return f"https://api.digitale-sammlungen.de/iiif/image/v2/{m[1]}_{int(m[2]):05d}"
    if m := re.search(r"gallica\.bnf\.fr/(?:iiif/)?(ark:/12148/\w+)/(f\d+)", url):
        return iiif.BNF_API + f"{m[1]}/{m[2]}"
    if m := re.search(r"digi\.vatlib\.it/view/([^/?#]+)/0*(\d+)", url):
        return manifest_base(f"https://digi.vatlib.it/iiif/{m[1]}/manifest.json", int(m[2]) - 1)
    if m := re.search(r"e-codices\.(?:unifr\.)?ch/\w\w/(\w+)/([^/?#]+)/([^/?#]+)", url):
        manifest = f"https://www.e-codices.unifr.ch/metadata/iiif/{m[1]}-{m[2]}/manifest.json"
        canvases = json.loads(fetch(manifest))["sequences"][0]["canvases"]
        return manifest_base(manifest, next(i for i, c in enumerate(canvases) if c["label"] == m[3]))
    if m := re.fullmatch(r"(.+)#(\d+)", url):
        return manifest_base(m[1], int(m[2]))
    if m := re.fullmatch(r"(https?://.+?)/(?:full|square|(?:pct:)?[\d.]+,[\d.]+,[\d.]+,[\d.]+)/[^/]+/!?[\d.]+/\w+\.\w+", url):
        return iiif.image_base(m[1])[0]
    raise ValueError(f"no image address known for {url}; give MANIFEST_URL#N or a IIIF image address")


def leaf_images(key):
    """(label, image base, size, viewer link) of each of a record's photographs."""
    if key.startswith("MPO-"):
        row = next(r for r in rows()[1] if r["id"] == key)
        photographs = {f"Bild {row['image']}": row["photograph"], **row.get("other_photographs", {})}
        for label, url in sorted(photographs.items()):
            base = source_base(url)
            yield label, base, size(base), f"{row['viewer']}_{base[-5:]}" if row["viewer"][-6:-5] != "_" else row["viewer"]
        return
    page = fetch(f"https://fragmentarium.ms/overview/{key}").decode("utf-8", "replace")
    links = sorted(set(re.findall(rf"/view/page/{key}/(\d+)/(\d+)", page)), key=lambda p: (int(p[0]), int(p[1])))
    canvases = iiif.canvases(key)
    for n, c in enumerate(canvases):
        name = urllib.parse.unquote(c["base"]).rsplit("/", 1)[-1]
        link = f"https://fragmentarium.ms/overview/{key}"
        named = re.search(rf"/view/page/{key}/(\d+/\d+)(?:(?!/view/page/).)*?{re.escape(name)}", page, re.S)
        if named:
            link = f"https://fragmentarium.ms/view/page/{key}/{named[1]}"
        elif len(links) == len(canvases):
            link = f"https://fragmentarium.ms/view/page/{key}/{'/'.join(links[n])}"
        yield f"canvas {n}, {c['label']}" + (f" [{c['note']}]" if c["note"] else ""), c["base"].replace(":443/", "/"), (c["w"], c["h"]), link


def crop_url(base, box, rotate=0):
    """Address of a crop the page can use: at most 1200 px wide, never enlarged by the server."""
    x, y, w, h = box
    sizes = ["max", "full"] if max(w, h) <= 1200 else ["1200,", "max", "full"]
    if "/iiif/image/v2/" in base:
        sizes = [s for s in sizes if s != "max"]
    for s in sizes:
        url = f"{base}/{x},{y},{w},{h}/{s}/{rotate}/default.jpg"
        try:
            if fetch(url)[:2] == b"\xff\xd8":
                return url
        except urllib.error.HTTPError:
            continue
    raise ValueError(f"the library does not serve this crop: {base} {box} {rotate}")


def plain(text):
    """Report text as one line, without Markdown emphasis or the marks for line and strip breaks."""
    return re.sub(r"\s+", " ", re.sub(r"\\?\||\*+|`+|(?<=\s)/(?=\s)", " ", text)).strip()


def faults(row, report):
    """What is wrong with a row's `passages`, given the text of its report."""
    pair, out = row["passages"], []
    if not {"language", "leaf", "source"} <= set(pair) <= {"language", "leaf", "source", "title", "summary"}:
        return [f"fields are {sorted(pair)}"]
    for language in {pair["language"], pair["source"].get("language", pair["language"])} - LANGUAGES:
        out.append(f"unknown language {language}")
    for name in ("leaf", "source"):
        side = {k: v for k, v in pair[name].items() if (name, k) != ("source", "language")}
        if set(side) != {"image", "link", "caption", "words"} or not all(isinstance(v, str) and v.strip() for v in side.values()):
            out.append(f"{name}: needs image, link, caption and words")
            continue
        if not REGION.fullmatch(side["image"]) or "books.google" in side["image"]:
            out.append(f"{name}: not a IIIF region address")
        if not side["link"].startswith("https://"):
            out.append(f"{name}: link is not https")
        if len(side["caption"]) > 100 or len(side["words"]) > 170:
            out.append(f"{name}: caption or words too long")
    if not out:
        out += [f"leaf: not in the report: {w}" for w in pair["leaf"]["words"].split(" … ") if plain(w) not in plain(report)]
    if re.search("—", json.dumps(pair, ensure_ascii=False)):
        out.append("em dash")
    return out


def rows():
    return (json.loads((ROOT / "data/fragments.json").read_text()), json.loads((ROOT / "data/mpo.json").read_text())["matches"])


def finished(draft):
    """The stored form of a drafted pair."""
    pair = {k: draft[k] for k in ("title", "summary", "language") if draft.get(k)}
    for name in ("leaf", "source"):
        s = draft[name]
        pair[name] = {"image": crop_url(s["base"], s["box"], s.get("rotate", 0)), "link": s["link"],
                      "caption": s["caption"], "words": s["words"]}
    if draft["source"].get("language"):
        pair["source"]["language"] = draft["source"]["language"]
    return pair


def checked(draft):
    """(finished pair, faults) for each drafted id."""
    known = {r["id"]: r for ledger in rows() for r in ledger}
    out = {}
    for key, d in draft.items():
        try:
            if known[key]["status"] != "identified":
                raise ValueError("not an identified row")
            pair = finished(d)
            out[key] = pair, faults({"passages": pair}, (ROOT / "fragments" / key / "README.md").read_text())
        except Exception as e:
            out[key] = None, [f"{type(e).__name__}: {e}"]
    return out


def view(base, out, box=None, rotate=0, width=1500):
    from PIL import Image, ImageDraw
    w, h = size(base)
    x, y, bw, bh = box or (0, 0, w, h)
    asked = min(width, bw)
    for s in (f"{asked},", "max", "full"):
        try:
            im = Image.open(io.BytesIO(fetch(f"{base}/{x},{y},{bw},{bh}/{s}/0/default.jpg"))).convert("RGB")
            break
        except urllib.error.HTTPError:
            continue
    else:
        raise ValueError(f"no image from {base}")
    if im.width != width and (im.width > width or bw < width):
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    scale = bw / im.width
    step = next(s for s in (20, 50, 100, 200, 500, 1000) if s / scale >= 60)
    across = [("x", v, (v - x) / scale) for v in range(-(-x // step) * step, x + bw, step)]
    down = [("y", v, (v - y) / scale) for v in range(-(-y // step) * step, y + bh, step)]
    tw, th = im.size
    im = im.rotate(-rotate, expand=True)
    # The rulers stay on the top and left edges, and keep naming native x and y, when the picture is turned.
    top, left = {0: (across, down), 180: ([(a, v, tw - p) for a, v, p in across], [(a, v, th - p) for a, v, p in down]),
                 90: ([(a, v, th - p) for a, v, p in down], across),
                 270: (down, [(a, v, tw - p) for a, v, p in across])}[rotate]
    page = Image.new("RGB", (im.width + 56, im.height + 22), "white")
    page.paste(im, (56, 22))
    draw = ImageDraw.Draw(page)
    for axis, v, p in top:
        draw.line((56 + p, 14, 56 + p, 22), fill="red", width=2)
        draw.text((59 + p, 4), f"{axis}{v}", fill="red")
    for axis, v, p in left:
        draw.line((46, 22 + p, 56, 22 + p), fill="red", width=2)
        draw.text((2, 23 + p), f"{axis}{v}", fill="red")
    page.save(out, quality=90)
    print(f"{base}\nnative {w}x{h}; shown {x},{y},{bw},{bh} at {1 / scale:.2f}x -> {out}")


def sheet(results, outdir, per=5, width=490):
    """Draw the pairs at the size the page shows them, `per` to an image."""
    from PIL import Image, ImageDraw, ImageFont
    outdir.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("Times New Roman.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    good = [(k, p) for k, (p, _) in results.items() if p]
    for n in range(0, len(good), per):
        blocks = []
        for key, pair in good[n:n + per]:
            sides = []
            for s in (pair["leaf"], pair["source"]):
                im = Image.open(io.BytesIO(fetch(s["image"]))).convert("RGB")
                scale = min(width / im.width, 340 / im.height)
                im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
                sides.append((im, s["caption"], s["words"]))
            block = Image.new("RGB", (2 * width + 20, max(i.height for i, _, _ in sides) + 90), "white")
            draw = ImageDraw.Draw(block)
            draw.text((0, 2), key, fill="red", font=font)
            for i, (im, caption, words) in enumerate(sides):
                block.paste(im, (i * (width + 20), 22))
                lines = [caption]
                for word in words.split():
                    if len(lines) == 1 or len(lines[-1]) + len(word) > 66:
                        lines.append(word)
                    else:
                        lines[-1] += " " + word
                draw.multiline_text((i * (width + 20), 26 + im.height), "\n".join(lines), fill="black", font=font)
            blocks.append(block)
        page = Image.new("RGB", (2 * width + 20, sum(b.height for b in blocks)), "white")
        y = 0
        for b in blocks:
            page.paste(b, (0, y))
            y += b.height
        page.save(outdir / f"sheet-{n // per + 1:02d}.png")
        print(outdir / f"sheet-{n // per + 1:02d}.png", " ".join(k for k, _ in good[n:n + per]))


def write(results):
    changed = {k: p for k, (p, f) in results.items() if p and not f}
    for name in ("fragments.json", "mpo.json"):
        path = ROOT / "data" / name
        data = json.loads(path.read_text())
        for r in data if isinstance(data, list) else data["matches"]:
            if r["id"] in changed:
                r["passages"] = changed[r["id"]]
        text = json.dumps(data, indent=1 if isinstance(data, list) else 2, ensure_ascii=False) + "\n"
        if text != path.read_text():
            path.write_text(text)
    print(f"wrote {len(changed)} of {len(results)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("leaf").add_argument("id")
    sub.add_parser("source").add_argument("url")
    v = sub.add_parser("view")
    v.add_argument("base")
    v.add_argument("out")
    v.add_argument("--box")
    v.add_argument("--rotate", type=int, default=0, choices=(0, 90, 180, 270), help="clockwise, as in the draft")
    v.add_argument("--width", type=int, default=1500)
    s = sub.add_parser("sheet")
    s.add_argument("draft", type=Path)
    s.add_argument("outdir", type=Path)
    p = sub.add_parser("pair")
    p.add_argument("draft", type=Path)
    p.add_argument("id")
    p.add_argument("--report", type=Path, help="the report, when it is not in fragments/ yet")
    sub.add_parser("apply").add_argument("draft", type=Path)
    a = ap.parse_args()
    if a.command == "leaf":
        for label, base, wh, link in leaf_images(a.id):
            print(f"{label}\n  base {base}\n  size {wh[0]}x{wh[1]}\n  link {link}")
    elif a.command == "source":
        base = source_base(html.unescape(a.url))
        print(base, "x".join(map(str, size(base))))
    elif a.command == "view":
        view(a.base, a.out, tuple(map(int, a.box.split(","))) if a.box else None, a.rotate, a.width)
    elif a.command == "pair":
        pair = finished(json.loads(a.draft.read_text())[a.id])
        report = a.report or ROOT / "fragments" / a.id / "README.md"
        if wrong := faults({"passages": pair}, report.read_text()):
            sys.exit("\n".join(wrong))
        print(json.dumps(pair, indent=1, ensure_ascii=False))
    else:
        results = checked(json.loads(a.draft.read_text()))
        for key, (_, wrong) in results.items():
            for w in wrong:
                print(f"{key}: {w}")
        if a.command == "sheet":
            sheet(results, a.outdir)
        else:
            write(results)


if __name__ == "__main__":
    main()
