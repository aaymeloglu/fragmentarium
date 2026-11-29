#!/usr/bin/env python3
"""Fetch a Fragmentarium fragment's images through IIIF, resolving each library's quirks.

    python3 tools/iiif.py F-ss0e info                 # canvases, sizes, working image base per canvas
    python3 tools/iiif.py F-ss0e overview OUTDIR      # every canvas at 1600 px wide
    python3 tools/iiif.py F-ss0e tiles OUTDIR [--canvas N] [--cols 2] [--rows 4] [--scale 2]
                                                      # cut canvas N into a grid of crops at native x scale
    python3 tools/iiif.py F-ss0e crop OUTDIR x,y,w,h [--canvas N] [--scale 2]
    python3 tools/iiif.py F-ss0e cache [--canvas N]   # every canvas (or one) at native size into the image cache

The image cache is $FRAGMENTARIUM_IMAGE_DIR or ~/.cache/fragmentarium/images, one folder per
record, shared with acquire_batch.py. Libraries go offline (hacks, upgrades, bot blocking), so cache a
record's canvases when you start work on it: overview, tiles and crop then cut from the cached native
image when Pillow is available, and still work while the library is down. The cache is never part
of the repository.

Quirks handled: Ghent (adore.ugent.be, libcatalog.ugent.be) manifests point at dead URLs and the working base is the
ExLibris service id inside the canvas; BnF manifests give gallica.bnf.fr/iiif addresses, which
answer scripts with 403, so they are rewritten to BnF's API host (openapi.bnf.fr, IIIF Image 3,
no upscaling); upscaling beyond about 2x is refused by most servers, so --scale is capped at 2.

A manifest can point several canvases at one image (the catalogue's fault, not the library's). The
canvases then look like different leaves in the record but download as the same picture. Such
canvases are corrected when the record's other images are numbered in step with their canvases and
the image at the expected number has exactly the size the manifest gives for that canvas; otherwise
they are marked as faults, `info` says so, and the fetching commands skip them.

A manifest can also point a canvas at an image of another record (F-g33t: four of five canvases).
Nothing in the manifest proves that, so it is a warning, never a refusal: where the stored file
names carry numbers and those numbers are neither in step with the canvases nor one unbroken run,
`info` says which canvases to distrust and compares the size the manifest declares with the size
the image service reports.

A server can answer a whole-image request with fewer pixels than were asked for (BnF's gateway
caps `full/` at 1500 px wide but serves regions at native size). `cache` checks the pixels it
received and, when they fall short of what the image service says it holds, rebuilds the image
from native-width regions (this step needs Pillow) rather than keep a reduced file under a native
name. `cache` records each image's source in the record's `acquisition.json`, by canvas number,
for `tilepacket.py`. Standard library only, apart from that stitching and local cropping.
"""
import base64
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

# Without an Accept header Fragmentarium answers 404 for some manifests that exist.
UA = {"User-Agent": "Mozilla/5.0 (fragmentarium tools)", "Accept": "*/*"}


GALLICA = "https://gallica.bnf.fr/iiif/"
BNF_API = "https://openapi.bnf.fr/iiif/image/v3/"


def image_base(base):
    """Working image-service base for a manifest's base: (base, file name, largest allowed scale)."""
    if base.startswith(GALLICA):
        return BNF_API + base[len(GALLICA):], "default.jpg", 1.0
    return base, "default.jpg", 2.0


def _token(base):
    """Decode an ExLibris image id (URL-quoted base64 JSON naming the stored file); None for other servers."""
    try:
        data = json.loads(base64.b64decode(urllib.parse.unquote(base.rsplit("/", 1)[1]) + "=="))
        return data if isinstance(data, dict) and isinstance(data.get("key"), str) else None
    except Exception:
        return None


def _numbered(base):
    """(sequence number in the stored file name, function building the base for another number), or None."""
    data = _token(base)
    found = re.search(r"_(\d{3,5})(_[A-Za-z]+\.\w+)$", data["key"]) if data else None
    if not found:
        return None
    width = len(found.group(1))

    def rebuilt(number):
        key = data["key"][:found.start(1)] + str(number).zfill(width) + found.group(2)
        packed = json.dumps({**data, "key": key}, separators=(",", ":")).encode()
        return base.rsplit("/", 1)[0] + "/" + urllib.parse.quote(base64.b64encode(packed).decode(), safe="")
    return int(found.group(1)), rebuilt


def get(url, timeout=60, tries=3, pause=2.0):
    """Bytes at `url`. Retries transient failures (servers throttle with 429/5xx). A server whose TLS
    certificate fails verification (dams.antwerpen.be) is fetched without verification, with a
    warning: the content is public images and catalogue data, and nothing is sent."""
    import ssl
    import time
    import urllib.error
    ctx = None
    for attempt in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout, context=ctx).read()
        except urllib.error.HTTPError as e:
            if e.code not in (404, 429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except urllib.error.URLError as e:
            if isinstance(e.reason, ssl.SSLCertVerificationError) and ctx is None:
                print(f"warning: TLS certificate of {urllib.parse.urlsplit(url).netloc} failed verification; "
                      "fetching without verification", file=sys.stderr)
                ctx = ssl._create_unverified_context()
                continue
            if attempt == tries - 1:
                raise
        time.sleep(pause * (attempt + 1))


def image_size(base):
    info = json.loads(get(base + "/info.json"))
    return info.get("width"), info.get("height")


def jpeg_size(data):
    """(width, height) from the frame header of JPEG bytes, or None when they hold no readable one.

    Read from the header so that checking what a server sent needs no Pillow. None means "cannot
    tell", not "wrong": callers keep such a file as it is."""
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 <= len(data):
        if data[i] != 0xFF:
            return None
        marker = data[i + 1]
        if marker == 0xFF:  # fill byte before a marker
            i += 1
        elif marker == 0x01 or 0xD0 <= marker <= 0xD9:  # markers without a length
            i += 2
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):  # a start-of-frame segment
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        else:
            i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return None


TILE = 1024
STITCHED = "region requests at native width, stitched"


def native(c, width, path, size=None, probe=None, pause=0.3):
    """Make the file at `path`, fetched as canvas `c`'s whole image `width` px wide, hold those pixels.

    Returns how the pixels were obtained, for acquisition.json: {"source": address} and, when they
    did not come from one whole-image request, "obtained": a description. A server may send fewer
    pixels than asked. If the image service holds more than was sent (`size`, else its info.json),
    the image is rebuilt from native-width regions of about TILE px and saved over the short file;
    that needs Pillow, and without it this raises rather than leave a reduced image under a native
    name. If the service holds no more than it sent, the manifest overstated the image: the file is
    kept and the result carries a "warning". On any exception the caller should delete a file it
    has just fetched."""
    full = {"source": f"{c['base']}/full/{width},/0/{c['ext']}"}
    got = jpeg_size(Path(path).read_bytes())
    if not got or got[0] >= width:
        return full
    w, h = size or (probe or image_size)(c["base"])
    if not (w and h) or w <= got[0]:
        return {**full, "warning": f"asked for {width} px wide but the image service holds only {w}x{h}; "
                                   f"saved as served, {got[0]}x{got[1]}"}
    try:
        from PIL import Image
    except ImportError:
        raise RuntimeError(f"the server sent {got[0]} px for a whole-image request of {width} px and the image must be "
                           "rebuilt from native regions, which needs Pillow: rerun as `uv run --group images python ...`") from None
    import time
    Image.MAX_IMAGE_PIXELS = None
    whole = Image.new("RGB", (w, h))
    for y in range(0, h, TILE):
        for x in range(0, w, TILE):
            tw, th = min(TILE, w - x), min(TILE, h - y)
            with Image.open(io.BytesIO(get(f"{c['base']}/{x},{y},{tw},{th}/{tw},/0/{c['ext']}", timeout=180))) as tile:
                if tile.size != (tw, th):
                    raise ValueError(f"region {x},{y},{tw},{th} came back as {tile.size[0]}x{tile.size[1]}; "
                                     "the server does not serve native regions either")
                whole.paste(tile, (x, y))
            time.sleep(pause)
    how = STITCHED
    if width < w:
        whole = whole.resize((width, max(1, round(h * width / w))), Image.LANCZOS)
        how += f", then reduced to {width} px wide"
    whole.save(path, quality=95)
    return {"source": c["base"], "obtained": how + f"; a whole-image request returned {got[0]} px"}


def resolve_duplicates(bases, sizes, probe=image_size):
    """Find canvases that share one image and correct those that can be verified.

    `bases` are the image bases in canvas order, `sizes` the (width, height) the manifest gives for
    each canvas. Returns (bases, notes): notes[i] is None for a sound canvas, a string starting
    "corrected" where the base was replaced, or one starting "FAULT" where the canvas shows another
    canvas's image and no verified replacement exists (when the file names give nothing to judge
    by, the first canvas using an image is left alone and the later ones are marked). A correction
    needs three things: the file
    names of the unshared images carry a number that runs in step with the canvas order; the shared
    one is out of step; and the image at the in-step number has the manifest's size for the canvas.
    """
    bases, notes = list(bases), [None] * len(bases)
    first = {}
    shared = {i for i, b in enumerate(bases) if first.setdefault(b, i) != i}
    shared |= {first[bases[i]] for i in shared}
    if not shared:
        return bases, notes
    parsed = [_numbered(b) for b in bases]
    offsets = {parsed[i][0] - i for i in range(len(bases)) if i not in shared and parsed[i]}
    offset = offsets.pop() if len(offsets) == 1 and len(bases) - len(shared) >= 3 else None
    for i in sorted(shared):
        if offset is not None and parsed[i] and parsed[i][0] == i + offset:
            continue  # this canvas is the rightful owner of the shared image
        if offset is None and first[bases[i]] == i:
            continue  # nothing to judge by: leave the first canvas that uses the image, flag the later ones
        owner = first[bases[i]] if first[bases[i]] != i else min(j for j in shared if bases[j] == bases[i] and j != i)
        notes[i] = f"FAULT: the manifest gives this canvas the same image as canvas {owner}; not the leaf it is labelled as"
        if offset is None or not parsed[i]:
            continue
        candidate = parsed[i][1](i + offset)
        try:
            size = tuple(probe(candidate))
        except Exception:
            continue
        if all(sizes[i]) and size == tuple(sizes[i]):
            notes[i] = (f"corrected: the manifest pointed at image {parsed[i][0]} (canvas {owner}'s); using image "
                        f"{i + offset}, whose size {size[0]}x{size[1]} matches the manifest's for this canvas")
            bases[i] = candidate
    return bases, notes


def out_of_run(bases, notes):
    """Canvases whose image may belong to another record, judged by the numbers in the stored file names.

    One record's images are normally numbered in step with its canvases, or at least form one
    unbroken run (canvases are sometimes listed out of order). When the numbers do neither, some
    canvas points outside the record: those out of step with the largest in-step group are
    returned, or every numbered canvas when no group stands out. Faulted canvases (already
    refused) and canvases without a number are left out of the judgement. Pure: no requests."""
    numbers = {}
    for i, base in enumerate(bases):
        parsed = None if (notes[i] or "").startswith("FAULT") else _numbered(base)
        if parsed:
            numbers[i] = parsed[0]
    if len(numbers) < 2 or len({n - i for i, n in numbers.items()}) == 1:
        return []
    values = sorted(numbers.values())
    if all(b - a == 1 for a, b in zip(values, values[1:])):
        return []
    groups = {}
    for i, n in numbers.items():
        groups.setdefault(n - i, []).append(i)
    ranked = sorted(groups.values(), key=len, reverse=True)
    if len(ranked[0]) >= 2 and len(ranked[0]) > len(ranked[1]):
        return sorted(i for i in numbers if i not in ranked[0])
    return sorted(numbers)


def declared_against_served(c, served):
    """One clause comparing the size the manifest declares for a canvas with the size the image service reports."""
    if tuple(served) == (c["w"], c["h"]):
        return f"the manifest's size {c['w']}x{c['h']} agrees with the image served"
    return (f"the manifest declares {c['w']}x{c['h']} but the image served is {served[0]}x{served[1]}: "
            "they disagree, so this is probably not the leaf the canvas is labelled as")


def cache_dir():
    return Path(os.environ.get("FRAGMENTARIUM_IMAGE_DIR")
                or Path.home() / ".cache" / "fragmentarium" / "images").expanduser()


def cached(fid, i, c):
    """Path of canvas i's native image in the cache, or None."""
    if not c.get("w"):
        return None
    p = cache_dir() / fid / f"canvas-{i}-w{c['w']}.jpg"
    return p if p.exists() else None


def manifest(fid):
    """The record's manifest, saved in the cache; the saved copy is used when Fragmentarium is unreachable."""
    u = f"https://fragmentarium.ms/metadata/iiif/{fid}/manifest.json"
    saved = cache_dir() / fid / "manifest.json"
    try:
        data = get(u)
    except Exception:
        if saved.exists():
            print(f"warning: manifest unreachable; using the cached copy {saved}", file=sys.stderr)
            return json.loads(saved.read_text())
        raise
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_bytes(data)
    return json.loads(data)


def canvases(fid):
    return canvases_of(manifest(fid))


def canvases_of(m, probe=image_size):
    """Working image base, size and any fault note for each canvas of a manifest (see module docstring)."""
    out = []
    for c in m["sequences"][0]["canvases"]:
        res = c["images"][0]["resource"]
        rid = res["@id"]
        svc = res.get("service")
        svc_id = svc.get("@id") if isinstance(svc, dict) else None
        if ("adore.ugent.be" in rid or "libcatalog.ugent.be" in rid) and svc_id:
            base = svc_id
        elif "/full/" in rid:
            base = rid.split("/full/")[0]
        else:
            base = svc_id or rid
        base, ext, max_scale = image_base(base)
        w, h = c.get("width"), c.get("height")
        if not (w and h):  # some manifests (e.g. Leuven lib.is) omit sizes; the image server's info.json has them
            try:
                w, h = probe(base)
            except Exception:
                pass
        out.append({"label": c.get("label"), "base": base, "ext": ext, "w": w, "h": h, "max_scale": max_scale})
    bases, notes = resolve_duplicates([c["base"] for c in out], [(c["w"], c["h"]) for c in out], probe)
    odd = out_of_run(bases, notes)
    for i, (c, base, note) in enumerate(zip(out, bases, notes)):
        c["base"], c["note"] = base, note
        c["warn"] = (f"WARNING: the image file numbers of this record are not one run; canvas{'es' if len(odd) > 1 else ''} "
                     f"{', '.join(map(str, odd))} may show another record's image. Check the size the manifest "
                     "declares against the image actually served") if i in odd else None
    return out


def record_sources(fid, entries):
    """Write source entries into the record's acquisition.json, one per canvas, keyed by `canvas`.

    `tilepacket.py` cites images from this file, so every cached canvas needs its entry. Entries for
    other canvases and the errors list are kept; an entry for the same canvas is replaced."""
    path = cache_dir() / fid / "acquisition.json"
    acq = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "fragment": fid, **({"manifest": f"https://fragmentarium.ms/metadata/iiif/{fid}/manifest.json"}
                            if fid.startswith("F-") else {}),  # bnf.py caches books under other names
        "sources": [], "errors": []}
    by = {s["canvas"]: s for s in acq.get("sources", [])}
    by.update((e["canvas"], e) for e in entries)
    acq["sources"] = [by[k] for k in sorted(by)]
    path.write_text(json.dumps(acq, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def recorded(fid):
    """Canvas numbers that already have a source entry in the record's acquisition.json."""
    path = cache_dir() / fid / "acquisition.json"
    return {s["canvas"] for s in json.loads(path.read_text(encoding="utf-8")).get("sources", [])} if path.exists() else set()


def usable(i, c):
    """False, with a message on stderr, for a canvas whose image is known to be another canvas's."""
    if (c.get("note") or "").startswith("FAULT"):
        print(f"canvas {i} skipped. {c['note']}", file=sys.stderr)
        return False
    return True


def fetch(url, path):
    data = get(url, timeout=180)
    Path(path).write_bytes(data)
    return len(data)


def local(src, box, width, path):
    """Cut native box (x, y, w, h) from a cached image at `width` pixels wide; False without Pillow."""
    try:
        from PIL import Image
    except ImportError:
        return False
    Image.MAX_IMAGE_PIXELS = None
    x, y, w, h = box
    with Image.open(src) as im:
        im.crop((x, y, min(x + w, im.size[0]), min(y + h, im.size[1]))).resize(
            (width, max(1, round(h * width / w))), Image.LANCZOS).save(path, quality=92)
    return Path(path).stat().st_size


def region(fid, i, c, box, width, path):
    """Bytes written for a region of canvas i: from the cache when possible, else from the library."""
    src = cached(fid, i, c)
    n = local(src, box, width, path) if src else False
    if n:
        return n
    x, y, w, h = box
    return fetch(f"{c['base']}/{x},{y},{w},{h}/{width},/0/{c['ext']}", path)


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    fid, cmd = argv[0], argv[1]
    opts = {k.lstrip("-"): v for k, v in zip(argv[2:], argv[3:]) if k.startswith("--")}
    args = [a for a in argv[2:] if not a.startswith("--") and a not in opts.values()]
    run(fid, canvases(fid), cmd, argv, opts, args)


def run(fid, cs, cmd, argv, opts, args):
    """Carry out one command on a list of canvases; `fid` names the output files."""
    if cmd == "info":
        for i, c in enumerate(cs):
            src = cached(fid, i, c)
            held = jpeg_size(src.read_bytes()) if src else None
            short = (": not a JPEG image; run `cache` to fetch it again" if src and not held else
                     f": the file holds only {held[0]}x{held[1]}; run `cache` to rebuild it" if src and held[0] < c["w"] else "")
            print(i, c["label"], c["w"], "x", c["h"], c["base"][:100], f"(cached{short})" if src else "")
            if c["note"]:
                print("   ", c["note"])
        warned = [i for i, c in enumerate(cs) if c.get("warn")]
        if warned:
            print(cs[warned[0]]["warn"] + ":")
        for i in warned:
            try:
                print(f"    canvas {i}: {declared_against_served(cs[i], image_size(cs[i]['base']))}")
            except Exception as e:
                print(f"    canvas {i}: the image service could not be asked for its size ({e})")
        return
    if cmd == "cache":
        folder = cache_dir() / fid
        folder.mkdir(parents=True, exist_ok=True)
        failed, entries, have = False, [], recorded(fid)
        for i, c in enumerate(cs):
            if "canvas" in opts and i != int(opts["canvas"]):
                continue
            if not usable(i, c) or not c["w"]:
                failed = failed or bool(c["note"])
                continue
            p = folder / f"canvas-{i}-w{c['w']}.jpg"
            with open(p, "rb") if p.exists() else io.BytesIO() as f:
                existed = f.read(2) == b"\xff\xd8"  # an error page saved as an image by an earlier run is fetched again
            try:
                if existed:
                    print(p, "already cached")
                else:
                    print(p, fetch(f"{c['base']}/full/{c['w']},/0/{c['ext']}", p), "bytes")
                if not jpeg_size(p.read_bytes()):
                    raise ValueError("the server did not send a JPEG image")
                how = native(c, c["w"], p)
            except Exception as e:
                failed = True
                if not existed:
                    p.unlink(missing_ok=True)  # never leave a reduced image under a native name
                print(f"canvas {i} not cached: {e}", file=sys.stderr)
                continue
            for key in ("obtained", "warning"):
                if how.get(key):
                    print(f"    canvas {i}: {how[key]}")
            if existed and "obtained" not in how:
                if i in have:
                    continue  # the entry written when the file was fetched still describes it
                # A file from an earlier run with no entry: its request was not recorded, so claim none.
                how = {"source": c["base"], "obtained": "already in the cache; the request that fetched it was not recorded"}
            entries.append({"canvas": i, "label": c["label"], "source": how["source"], "native_width": c["w"],
                            "native_height": c["h"], "requested_width": c["w"],
                            **{k: how[k] for k in ("obtained", "warning") if how.get(k)},
                            **({"note": c["note"]} if c["note"] else {})})
        if entries:
            record_sources(fid, entries)
        if failed:
            sys.exit(2)
        return
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    scale = min(float(opts.get("scale", 2)), 2.0)
    sel = [int(opts["canvas"])] if "canvas" in opts else range(len(cs))
    skipped = [i for i in sel if not usable(i, cs[i])]
    sel = [i for i in sel if i not in skipped]
    if cmd == "overview":
        for i in sel:
            c = cs[i]
            p = out / f"{fid}_c{i}_overview.jpg"
            src = cached(fid, i, c)
            n = local(src, (0, 0, c["w"], c["h"]), 1600, p) if src else False
            print(p, n or fetch(f"{c['base']}/full/1600,/0/{c['ext']}", p), "bytes")
    elif cmd == "tiles":
        cols, rows = int(opts.get("cols", 2)), int(opts.get("rows", 4))
        for i in sel:
            c = cs[i]
            if not (c["w"] and c["h"]):
                print("canvas", i, "has no size in manifest; use crop with explicit coordinates")
                continue
            tw, th = c["w"] // cols, c["h"] // rows
            for r in range(rows):
                for k in range(cols):
                    x, y = k * tw, r * th
                    p = out / f"{fid}_c{i}_r{r}c{k}.jpg"
                    n = region(fid, i, c, (x, y, tw, th), int(tw * min(scale, c['max_scale'])), p)
                    print(p, n, "bytes")
    elif cmd == "crop":
        x, y, w, h = (int(v) for v in args[1].split(","))
        for i in sel:
            c = cs[i]
            p = out / f"{fid}_c{i}_{x}_{y}_{w}x{h}.jpg"
            print(p, region(fid, i, c, (x, y, w, h), int(w * min(scale, c['max_scale'])), p), "bytes")
    else:
        sys.exit(__doc__)
    if skipped:
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
