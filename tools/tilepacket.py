#!/usr/bin/env python3
"""Build neutral reading packets of overview plus reading-size tiles from an acquire_batch cache.

    uv run --group images python tools/tilepacket.py SPEC.json --cache /tmp/source-images \
        --packets /tmp/neutral-packets --work /tmp/tiles --mapping /tmp/mapping.json

A whole native image is too reduced, when a reader views it, for small script: the first reader
then reports gaps that are a property of the view, not of the leaf. This cuts each chosen text
area into a grid of overlapping native-pixel tiles, adds one reduced overview per canvas for
layout, and registers them as a packet with `readings.py packet` under a neutral name.

SPEC.json maps a fragment id to a list of areas, each
    [canvas, [x0, y0, x1, y1], columns, rows, rotate]  or  [..., rotate, "mirror"]
where the box is in fractions of the image (0-1), columns x rows is the grid over that box, and
rotate is 0, 90, 180 or 270 degrees counterclockwise (for sideways or upside-down leaves); an
optional sixth item "mirror" flips the image left to right first, for an offset (mirror-image
transfer), so that the reader sees it the right way round. Aim
for tiles of ten to twenty lines, one column wide. Tiles overlap their neighbours by --overlap.

A reader shown too many images loses some and then writes from memory, so a packet (overviews plus
tiles) is refused above --max-images (default 45): read fewer canvases (the rest go to the research
reader), use coarser grids, or give null grids and let the tool choose. Columns and rows may be given as null, as in [0, [0.2, 0.1, 0.9, 0.9], null, null, 0];
the grid is then chosen from native pixels, tiles of --tile pixels (default 1500) or, if the
fragment's packet would pass --max-images, the smallest larger tile size that keeps it within.

Where a record's images carry modern additions that name or transcribe the text (a typed
transcription slip, a pencilled identification), the value may instead be
    {"areas": [...as above...], "mask": [[canvas, [x0, y0, x1, y1]], ...]}
and each masked box (fractions, as above) is painted grey in that canvas's overview and tiles.
The source citations say which boxes were masked. Mask only such additions, never manuscript text.

Each canvas's image and public address are looked up in the cache's `acquisition.json` by canvas
number (`acquire_batch.py` and `iiif.py cache` both write it); a canvas without an entry stops the
run. An image that was stitched from region requests is cited by its image service address with
that fact.

The mapping file keeps, for each fragment, the packet path, the tile files in packet order and
one public source citation per image (IIIF URL, native box, rotation) ready for
`readings.py freeze --image-source`. Keep the mapping and the cache away from the reader.
Needs Pillow (dependency group `images`).
"""
import argparse
import glob
import json
import os
import subprocess
import sys


def grid(box, cols, rows, overlap=0.12):
    """Overlapping tile boxes (x0, y0, x1, y1) covering box, row by row, clipped to the box."""
    if cols < 1 or rows < 1 or not 0 <= overlap < 1:
        raise ValueError("cols and rows must be at least 1 and overlap in [0, 1)")
    x0, y0, x1, y1 = box
    if not (x0 < x1 and y0 < y1):
        raise ValueError("empty box")
    tw, th = (x1 - x0) / cols, (y1 - y0) / rows
    out = []
    for r in range(rows):
        for c in range(cols):
            out.append((max(x0, int(x0 + c * tw - overlap * tw)), max(y0, int(y0 + r * th - overlap * th)),
                        min(x1, int(x0 + (c + 1) * tw + overlap * tw)), min(y1, int(y0 + (r + 1) * th + overlap * th))))
    return out


def source(cache, fid, canvas):
    """(acquisition.json entry, image path) of a canvas, found by the entry's `canvas` number.

    Not by position in the list: a skipped or failed canvas, or canvases cached later by
    `iiif.py cache`, shift positions, and the citation would then name another canvas's image. The
    file is the one the entry describes (its `requested_width`), since a cache can hold a canvas at
    more than one width."""
    acq = json.load(open(os.path.join(cache, fid, "acquisition.json")))
    found = [s for s in acq["sources"] if s.get("canvas") == canvas]
    if not found:
        failed = [e.get("error") for e in acq.get("errors", []) if e.get("canvas") == canvas]
        sys.exit(f"{fid}: acquisition.json has no source entry for canvas {canvas}"
                 + (f" (it failed: {failed[0]})" if failed else
                    f"; cache it with `iiif.py {fid} cache --canvas {canvas}`, which records its source"))
    width = found[0].get("requested_width")
    path = os.path.join(cache, fid, f"canvas-{canvas}-w{width}.jpg")
    if not (width and os.path.exists(path)):
        files = sorted(glob.glob(os.path.join(cache, fid, f"canvas-{canvas}-w*.jpg")))
        if len(files) != 1:
            sys.exit(f"{fid}: canvas {canvas} has {len(files)} cached images and its source entry does not say which")
        path = files[0]
    return found[0], path


def image_size(cache, fid, canvas):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    with Image.open(source(cache, fid, canvas)[1]) as im:
        return im.size


def count(areas):
    """Images in a packet: one overview per (canvas, rotation, mirror) plus every tile."""
    views = {(a[0], a[4], "mirror" in a[5:]) for a in areas}
    return len(views) + sum(a[2] * a[3] for a in areas)


def auto_grid(areas, sizes, tile=1500, max_images=45, step=100):
    """Fill in null columns/rows with the grid for the smallest tile size (from `tile` up) that keeps
    the packet within max_images; `sizes` maps canvas to its native (width, height)."""
    if not any(a[2] is None or a[3] is None for a in areas):
        return areas
    longest = max(max(s) for s in sizes.values())
    size = tile
    while True:
        out = []
        for canvas, frac, cols, rows, *rest in areas:
            w, h = sizes[canvas]
            if cols is None or rows is None:
                rot = rest[0] if rest else 0
                bw, bh = (frac[2] - frac[0]) * w, (frac[3] - frac[1]) * h
                cols = max(1, -(-int(bw) // size))
                rows = max(1, -(-int(bh) // size))
            out.append([canvas, frac, cols, rows, *rest])
        if count(out) <= max_images or size > longest:
            return out
        size += step


def build(fid, areas, cache, work, packet, overlap, overview, mask=()):
    from PIL import Image, ImageDraw
    Image.MAX_IMAGE_PIXELS = None
    os.makedirs(work, exist_ok=True)
    files, sources, seen = [], [], set()
    for n, (canvas, frac, cols, rows, rot, *opt) in enumerate(areas):
        mirror = "mirror" in opt
        src, path = source(cache, fid, canvas)
        # An image not fetched by one whole-image request (stitched from regions) is cited by its
        # image service address with how the pixels were obtained.
        url = src["source"] + (f" ({src['obtained']})" if src.get("obtained") else "")
        label = src.get("label")
        im = Image.open(path).convert("RGB")
        w, h = im.size
        masked = [m for c, m in mask if c == canvas]
        for m in masked:
            ImageDraw.Draw(im).rectangle((int(m[0] * w), int(m[1] * h), int(m[2] * w), int(m[3] * h)), fill=(128, 128, 128))
        if masked:
            note = "; masked (modern additions) " + ", ".join(
                f"{int(m[0] * w)},{int(m[1] * h)},{int(m[2] * w)},{int(m[3] * h)}" for m in masked)
        else:
            note = ""
        how = ("mirrored left to right" if mirror else "") + (" and " if mirror and rot else "") + \
            (f"rotated {rot} degrees counterclockwise" if rot else "")
        if (canvas, rot, mirror) not in seen:
            seen.add((canvas, rot, mirror))
            ov = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if mirror else im.copy()
            ov = ov.rotate(rot, expand=True) if rot else ov
            ov.thumbnail((overview, overview))
            p = os.path.join(work, f"c{canvas}-r{rot}{'-m' if mirror else ''}-overview.jpg")
            ov.save(p, quality=90)
            files.append(p)
            sources.append(f"{url} (canvas {canvas}, {label}): whole image {w}x{h}"
                           + (f" {how} and" if how else "")
                           + f" reduced to {ov.size[0]}x{ov.size[1]} for layout" + note)
        box = (int(frac[0] * w), int(frac[1] * h), int(frac[2] * w), int(frac[3] * h))
        for k, b in enumerate(grid(box, cols, rows, overlap)):
            tile = im.crop(b)
            if mirror:
                tile = tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if rot:
                tile = tile.rotate(rot, expand=True)
            p = os.path.join(work, f"a{n}-c{canvas}-x{b[0]}-y{b[1]}.jpg")
            tile.save(p, quality=92)
            files.append(p)
            sources.append(f"{url} (canvas {canvas}, {label}): native-pixel box {b[0]},{b[1]},{b[2]},{b[3]}"
                           + (f", {how}" if how else "")
                           + f"; unrotated grid position column {k % cols + 1} of {cols}, row {k // cols + 1} of {rows}" + note)
    readings = os.path.join(os.path.dirname(os.path.abspath(__file__)), "readings.py")
    subprocess.run([sys.executable, readings, "packet", packet, *files], check=True, stdout=subprocess.DEVNULL)
    return {"packet": packet, "files": files, "sources": sources}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--cache", required=True, help="acquire_batch.py --output directory")
    ap.add_argument("--packets", required=True, help="new directory for packet-NN folders")
    ap.add_argument("--work", required=True, help="directory for the cut tiles")
    ap.add_argument("--mapping", required=True, help="JSON file to write (coordinator only)")
    ap.add_argument("--overlap", type=float, default=0.12)
    ap.add_argument("--overview", type=int, default=1800, help="longest side of the layout overview")
    ap.add_argument("--max-images", type=int, default=45, help="most images in one packet (default 45)")
    ap.add_argument("--tile", type=int, default=1500, help="starting tile size in native pixels for null grids")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    plans = {}
    for fid, entry in spec.items():
        areas, mask = (entry["areas"], entry.get("mask", [])) if isinstance(entry, dict) else (entry, [])
        areas = [list(x) + [0] * (5 - len(x)) for x in areas]
        sizes = {x[0]: image_size(a.cache, fid, x[0]) for x in areas if x[2] is None or x[3] is None}
        areas = auto_grid(areas, sizes, a.tile, a.max_images)
        if count(areas) > a.max_images:
            sys.exit(f"{fid}: {count(areas)} images in one packet, more than --max-images {a.max_images}; "
                     "read fewer canvases, use coarser grids, or give null grids")
        plans[fid] = (areas, mask)
    mapping = {}
    for n, (fid, (areas, mask)) in enumerate(plans.items(), 1):
        mapping[fid] = build(fid, areas, a.cache, os.path.join(a.work, fid),
                             os.path.join(a.packets, f"packet-{n:02d}"), a.overlap, a.overview, mask)
        print(fid, f"packet-{n:02d}", len(mapping[fid]["files"]), "images")
    with open(a.mapping, "w", encoding="utf-8") as f:
        json.dump(mapping, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
