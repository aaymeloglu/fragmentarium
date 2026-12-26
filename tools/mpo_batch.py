"""Prepare and check Swedish MPO batches. See tools/MPO.md for the file formats."""

import argparse
import csv
import io
import json
from pathlib import Path
import re
import sys
import tempfile

from PIL import Image, ImageDraw

import contactsheet
import fetch_mpo
from readings import require, sha

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path.home() / ".cache" / "fragmentarium" / "mpo"
BASIS = ("Image-only passages, before targeted searches. AI reader. "
         "Full photograph converted to PNG, rotated where indicated.")


def load(path):
    return json.loads(path.read_bytes())


def ids(plan):
    numbers = plan["draw"]
    require(isinstance(numbers, list) and numbers and all(type(n) is int and n > 0 for n in numbers), "Expected positive MPO numbers")
    require(len(numbers) == len(set(numbers)), "Repeated MPO number in draw")
    return set(numbers)


def packets(plan):
    """Keep packet and page order. One record can have several distinct views."""
    expected = ids(plan)
    seen = set()
    for name, views in plan["packets"].items():
        require(re.fullmatch(r"[a-z][a-z0-9_-]*", name) and views, f"Invalid packet: {name}")
        for n, bild, rotation in views:
            require(all(type(x) is int for x in (n, bild, rotation)) and bild > 0
                    and rotation in (0, 90, -90, 180), f"Invalid view in {name}")
            require((n, bild) not in seen, f"Repeated view: MPO {n}, Bild {bild}")
            seen.add((n, bild))
    require({n for n, _ in seen} == expected, "Packet coverage differs from draw")
    return plan["packets"]


def immutable(path, data):
    """A retry can finish a partial run, but cannot replace an earlier input."""
    if path.exists():
        require(path.read_bytes() == data, f"Conflicting file: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(data)
        path.hardlink_to(staged)


def archive_id(n, row):
    """Some v1.1 additions use a separate Riksarkivet image series."""
    nominal = f"R1{n:06d}"
    if row is None:
        return nominal
    match = re.fullmatch(r"https://lbiiif\.riksarkivet\.se/arkis!(R1[0-9]{6})/manifest", row["iiif_manifest"])
    require(match and int(row["signatur"]) == n, f"Check manifest for MPO {n}")
    ident = match[1]
    if ident != nominal or row.get("bildbetrachter"):
        require(row.get("bildbetrachter") == f"https://sok.riksarkivet.se/bildvisning/{ident}",
                f"Check viewer for MPO {n}")
    return ident


def sources(n, manifest, row=None):
    ident = archive_id(n, row)
    base = f"https://lbiiif.riksarkivet.se/arkis!{ident}"
    # A separate series may look like the nominal ID of an unrelated record.
    # Reject conflicting numbers even when the URL follows the usual pattern.
    numbers = {int(m[1]) for label in manifest.get("label", {}).get("sv", [])
               if (m := re.search(r"/([0-9]+)(?: |$)", label))}
    if numbers or ident != f"R1{n:06d}":
        require(numbers == {n}, f"Check label for MPO {n}")
    require(manifest["id"] == base + "/manifest" and manifest["items"], f"Wrong or empty manifest for MPO {n}")
    views = []
    for bild, canvas in enumerate(manifest["items"], 1):
        body = canvas["items"][0]["items"][0]["body"]
        require(body["id"].startswith(f"{base}_{bild:05d}/"), f"Wrong photograph for MPO {n}, Bild {bild}")
        views.append(body)
    return views


def photograph(raw, body):
    image = Image.open(io.BytesIO(raw))
    require(image.size == (body["width"], body["height"]), f"Wrong image size for {body['id']}")
    image.load()
    return image


def fetch(plan, work, catalogue):
    """Read only the selected public rows. Cache the original manifest and every Bild."""
    wanted = ids(plan)
    with catalogue.open(encoding="utf-8-sig", newline="") as f:
        rows = {int(row["signatur"]): row for row in csv.DictReader(f)
                if row["signatur"].isdigit() and int(row["signatur"]) in wanted}
    require(rows.keys() == wanted, f"Missing catalogue rows: {sorted(wanted - rows.keys())}")
    require(len({archive_id(n, row) for n, row in rows.items()}) == len(rows),
            "Repeated archive number in draw")
    files = []
    immutable(work / "catalogue.json", json.dumps(rows, ensure_ascii=False, indent=2).encode())
    for n in plan["draw"]:
        url = rows[n]["iiif_manifest"]
        path = work / f"{n}.json"
        raw = path.read_bytes() if path.exists() else fetch_mpo.get(url)
        views = sources(n, json.loads(raw), rows[n])
        immutable(path, raw)
        for bild, body in enumerate(views, 1):
            path = work / f"{n}-{bild}.jpg"
            raw = path.read_bytes() if path.exists() else fetch_mpo.get(body["id"])
            with photograph(raw, body):
                immutable(path, raw)
            files.append(path)
    for i, cells in enumerate(contactsheet.layout(len(files), 30, 6), 1):
        sheet = Image.new("RGB", (900, 196 * (cells[-1][2] + 1)), "white")
        draw = ImageDraw.Draw(sheet)
        for index, col, row in cells:
            with Image.open(files[index]) as im:
                im.thumbnail((148, 174))
                sheet.paste(im, (150 * col, 196 * row))
            draw.text((150 * col, 196 * row + 175), files[index].stem, fill="black")
        sheet.save(work / f"sheet-{i}.jpg", quality=90)


def prepare(plan, work, verify=False):
    """Reconstruct from the original on freeze to verify both the mapping and the exact PNG."""
    groups = packets(plan)
    rows = load(work / "catalogue.json")
    immutable_plan = work / "packet-plan.json"
    encoded = json.dumps(plan, indent=2).encode()
    if verify:
        require(immutable_plan.read_bytes() == encoded, "Plan changed after preparing the packets")
    else:
        immutable(immutable_plan, encoded)
    for name, views in groups.items():
        directory = work / "readers" / name
        images = []
        for i, (n, bild, rotation) in enumerate(views, 1):
            bodies = sources(n, load(work / f"{n}.json"), rows[str(n)])
            require(bild <= len(bodies), f"Missing Bild {bild} for MPO {n}")
            body = bodies[bild - 1]
            raw = (work / f"{n}-{bild}.jpg").read_bytes()
            with photograph(raw, body) as im:
                rotated = im.rotate(rotation, expand=True) if rotation else im
                rotated.info.clear()  # Camera metadata can identify the object.
                png = io.BytesIO()
                rotated.save(png, "PNG")
                width, height = rotated.size
            path = directory / f"{i}.png"
            if verify:
                require(path.read_bytes() == png.getvalue(), f"Changed reader image: {path}")
            else:
                immutable(path, png.getvalue())
            images.append(dict(image=i, mpo=n, bild=bild, source=body["id"], source_sha256=sha(raw),
                               counterclockwise_degrees=rotation, width=width, height=height,
                               png_sha256=sha(png.getvalue())))
        require(set(directory.iterdir()) == {directory / f"{i}.png" for i in range(1, len(images) + 1)},
                f"Unexpected reader files in {directory}")
        mapping = work / "maps" / f"{name}.json"
        if not verify:
            immutable(mapping, json.dumps(images, indent=2).encode())
        require(load(mapping) == images, f"Changed packet mapping: {name}")
        yield name, images


def sections(response, images):
    text = response.decode("utf-8")
    require(not re.search(r"@|/Users/|/tmp/|/home/|https?://|file://", text), "Check response for private material")
    parts = re.split(r"^## ([^\r\n]*)\r?$", text, flags=re.M)
    require(parts[1::2] == [str(i) for i in range(1, len(images) + 1)], "Missing or reordered headings")
    require(all(section.strip() for section in parts[2::2]), "Empty reading")
    return parts[2::2]


def freeze(plan, work, audit):
    outputs = {}
    for name, images in prepare(plan, work, verify=True):
        response = (work / "responses" / f"{name}.md").read_bytes()
        sections(response, images)
        meta = dict(packet=name, basis=BASIS, images=images, response_sha256=sha(response))
        outputs[audit / f"{name}.md"] = response
        outputs[audit / f"{name}.json"] = (json.dumps(meta, indent=2) + "\n").encode()
    for path, data in outputs.items():
        require(not path.exists() or path.read_bytes() == data, f"Conflicting file: {path}")
    for path, data in outputs.items():
        immutable(path, data)


def passages(section, bild):
    """Only indented lines are readings. Preserve the original MPO query conventions."""
    for block in section.replace("\r\n", "\n").strip("\n").split("\n\n"):
        lines = [s.strip() for s in block.splitlines() if s.startswith("    ")]
        text = "\n".join(lines).replace("-\n", "").replace("(", "").replace(")", "")
        for piece in re.split(r"\[.*?\]", text):
            words = " ".join(w.strip("?") for w in piece.split() if not w[0].isdigit())
            if len(words) > 3:
                yield {"text": words, "ref": f"Bild {bild}"}


def queries(plan, audit):
    groups = {}
    for name, views in packets(plan).items():
        meta = load(audit / f"{name}.json")
        response = (audit / f"{name}.md").read_bytes()
        require(meta["packet"] == name and sha(response) == meta["response_sha256"], f"Changed packet: {name}")
        for i, (image, view, section) in enumerate(zip(meta["images"], views, sections(response, meta["images"]),
                                                       strict=True), 1):
            n, bild, rotation = view
            require((image["image"], image["mpo"], image["bild"], image["counterclockwise_degrees"])
                    == (i, n, bild, rotation), f"Plan differs from frozen packet: {name} {i}")
            groups.setdefault(n, []).extend(passages(section, bild))
    return [dict(fragment=f"MPO{n}", passages=parts) for n, parts in groups.items() if parts]


def tally(plan, ledger, findings):
    """Check proposed outcomes by ID, independent of ledger order or earlier batch totals."""
    batch = ids(plan)
    matched = [row["mpo"] for row in ledger["matches"]]
    unresolved = ledger["unresolved"]
    require(len(set(matched + unresolved)) == len(matched) + len(unresolved), "Duplicate or overlapping ledger IDs")
    require({p.stem for p in findings.glob("*.json") if p.stem.isdigit()} == {str(n) for n in batch},
            "Findings differ from draw")
    for n in batch:
        finding = load(findings / f"{n}.json")
        require(finding["n"] == n, f"Wrong finding for MPO {n}")
        fields = finding.keys() & {"open", "title"}
        require(len(fields) == 1, f"Missing or ambiguous outcome: MPO {n}")
        value = finding[fields.pop()]
        require(isinstance(value, str) and value.strip(), f"Empty outcome: MPO {n}")
        require(n in (unresolved if "open" in finding else matched), f"Ledger disagrees for MPO {n}")
    return {"records": len(batch), "matches": len(batch.intersection(matched)),
            "unresolved": sorted(batch.intersection(unresolved))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("fetch", "prepare", "freeze", "queries", "tally"):
        cmd = commands.add_parser(name)
        cmd.add_argument("plan", type=Path)
        if name in ("fetch", "prepare", "freeze"):
            cmd.add_argument("work", type=Path)
        if name == "fetch":
            cmd.add_argument("--catalogue", type=Path, default=CACHE / "24537476/mpo.csv")
        if name == "freeze":
            cmd.add_argument("--attest-isolated", required=True, action="store_true")
        if name in ("freeze", "queries"):
            cmd.add_argument("audit", type=Path)
        if name == "tally":
            cmd.add_argument("findings", type=Path)
            cmd.add_argument("--ledger", type=Path, default=ROOT / "data/mpo.json")
    args = parser.parse_args()
    try:
        plan = load(args.plan)
        if args.command == "fetch":
            fetch(plan, args.work, args.catalogue)
        elif args.command == "prepare":
            for name, images in prepare(plan, args.work):
                print(name, len(images))
        elif args.command == "freeze":
            freeze(plan, args.work, args.audit)
        elif args.command == "queries":
            print(json.dumps(queries(plan, args.audit), ensure_ascii=False))
        else:
            print(json.dumps(tally(plan, load(args.ledger), args.findings)))
    except (ValueError, KeyError, IndexError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
