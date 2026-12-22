#!/usr/bin/env python3
"""Record research results in the ledger, and install the report of an identification.

    uv run python tools/record.py results.json --batch batch-2026-10-12b --reader 'model, role'

`results.json` maps fragment ids to results:

    {"F-xxxx": {"status": "partial", "confidence": "medium",
                "identification": "...", "note": "...", "verify": "https://..."},
     "F-yyyy": {"status": "identified", "confidence": "high", "identification": "...", "note": "...",
                "verify": "https://...", "report": "F-yyyy.README.md", "assisted": "F-yyyy.assisted.txt",
                "sources": ["Edition, pp. 1-2"], "reason": "why the reading was revised with the source"}}

Every result updates the fragment's ledger row and sets `examined`. An identified result must be
`high`, must bring a report and a `kind` (one of `KINDS`, the site's filter; an archival document is
`document`), and gets `identified_on` (kept if already set). `report` is copied to
`fragments/<id>/README.md`; `assisted` is saved as the source-assisted reading `<batch>-source-assisted`,
linked to the first reading `<batch>-image-only`. An identified result whose identification the
scholarship had already published for this fragment carries `known_from` (the citation): it is
recorded like any other and kept off the site and out of its count. An update to an identified
row retains its citation unless given a new one or an explicit JSON null to clear it. Supply
`identified_on` when changing to a different work. A downgrade clears both fields. An archival document carries
`"document": true` (its `verify` is a record of the act, labelled as such on the site). An identified or partial result carries a `fragmentarium` block (the fields for the
Fragmentarium record, CONVENTIONS.md), or keeps the one already on the row; it is refused without one.
The block's shapes are checked for every result before anything is written (`block_faults`): the site
builder prints these fields as they stand, so a list where a string belongs breaks the build.
`thumbnail_canvas`
points the thumbnail at that canvas of the manifest (cached by `acquire_batch.py`, else fetched),
for records whose first canvas is the back. A report supplied from its final path stays in place. All changes are
prepared before installation. On a write error earlier replacements are rolled back. Reruns must
supply the same assisted reading and provenance or use a new batch name. Paths are relative to the results file. Reports
and readings are refused if they contain a local path. Rebuild the site afterwards
(`docs/_build_site.py`). Standard library only.
"""
import argparse
from contextlib import ExitStack
import datetime
import json
import os
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import readings
import register

ROOT = Path(__file__).resolve().parents[1]
STATUS = {"identified": {"high"}, "partial": {"medium", "low"}, "unidentified": {"none"}}
KINDS = {"theology", "law", "science", "arts", "liturgy", "document"}
LOCAL = re.compile(r"/Users/|/home/|/tmp/|/private/")


def block_faults(block):
    """What is wrong with the shapes in a `fragmentarium` block, as "field must be ..." strings; [] when sound.

    The shapes are the ones CONVENTIONS.md gives and the site builder prints without conversion.
    Fields are optional here (which ones a row needs is checked elsewhere); unknown fields are let be."""
    if not isinstance(block, dict):
        return ["fragmentarium must be an object"]
    faults = []

    def strings(where, holder, keys):
        faults.extend(f"{where}{k} must be a string, not {type(holder[k]).__name__}"
                      for k in keys if k in holder and not isinstance(holder[k], str))

    def listed(key, item, good):
        value = block.get(key, [])
        if not isinstance(value, list):
            faults.append(f"{key} must be a list, not {type(value).__name__}")
            return []
        faults.extend(f"{key}[{n}] must be {item}" for n, v in enumerate(value) if not good(v))
        return [(n, v) for n, v in enumerate(value) if good(v)]

    strings("", block, ("title", "subtitle", "liturgica", "dated"))
    for key in ("tags", "places", "bibliography"):
        listed(key, "a string", lambda v: isinstance(v, str))
    listed("persons", 'an object {"role": string, "name": string}',
           lambda v: isinstance(v, dict) and all(isinstance(v.get(k), str) for k in ("role", "name")))
    for n, item in listed("content", "an object", lambda v: isinstance(v, dict)):
        strings(f"content[{n}].", item, ("locus", "text_language", "title", "persons", "description", "remarks"))
    return faults


def manifest_of(fid, row, cache):
    path = Path(cache) / fid / "manifest.json" if cache else None
    if path and path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    import urllib.request
    with urllib.request.urlopen(row["manifest"], timeout=60) as r:
        return json.load(r)


def install(root, outputs):
    """Stage complete files on the same filesystem. Install the ledger last."""
    with TemporaryDirectory(dir=root) as directory, ExitStack() as undo:
        staged = {}
        for i, (dest, content) in enumerate(outputs.items()):
            src = Path(directory) / str(i)
            src.write_bytes(content)
            backup = None
            if dest.exists():
                if dest.read_bytes() == content:
                    continue
                if dest.parent.name == "readings":
                    raise ValueError(f"Cannot replace a preserved reading: {dest}")
                backup = src.with_suffix(".old")
                shutil.copy2(dest, backup)
            staged[dest] = src, backup
        for dest, (src, backup) in staged.items():
            for parent in reversed(dest.parents):
                if not parent.exists():
                    parent.mkdir()
                    undo.callback(parent.rmdir)
            if backup is None:
                os.link(src, dest)  # Exclusive creation, including for preserved readings.
                undo.callback(dest.unlink)
            else:
                src.replace(dest)
                undo.callback(backup.replace, dest)
        undo.pop_all()


def plan_revision(root, fid, batch, reader, base, result, outputs):
    args = argparse.Namespace(
        fragment=fid, name=f"{batch}-source-assisted", first=f"{batch}-image-only",
        text=base / result["assisted"], reader=reader,
        source=result["sources"], reason=result["reason"])
    target, proposed = readings.prepare(root, fid, args.name, readings.revision(root, args))
    if LOCAL.search(proposed["text"]):
        raise ValueError(f"{fid}: assisted reading contains a local path")
    readings.validate(proposed, target)
    if target.exists():
        existing = json.loads(target.read_bytes())
        readings.validate(existing, target)
        proposed["captured_at"] = existing["captured_at"]
        if existing != proposed:
            raise ValueError(f"{fid}: assisted reading or provenance differs. Use a new batch name")
    else:
        outputs[target] = readings.encoded(proposed)


def apply(root, results, base, batch, reader, today, cache=None):
    ledger_path = root / "data" / "fragments.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    rows = {row["id"]: row for row in ledger}
    outputs = {}
    for fid, result in results.items():
        if not readings.FRAGMENT.fullmatch(fid) or fid not in rows:
            raise ValueError(f"Unknown fragment: {fid}")
        block = result.get("fragmentarium") or rows[fid].get("fragmentarium")
        faults = block_faults(block) if block is not None else []
        if faults:
            raise ValueError(f"{fid}: `fragmentarium` block refused: " + "; ".join(faults))
        row = rows[fid]
        status, confidence = result["status"], result["confidence"]
        if confidence not in STATUS[status]:
            raise ValueError(f"{fid}: {status} cannot have confidence {confidence}")
        if status == "identified" and not result.get("report"):
            raise ValueError(f"{fid}: an identification needs a report")
        kind = "document" if result.get("document") else result.get("kind")
        if status == "identified" and kind not in KINDS:
            raise ValueError(f"{fid}: an identification needs a kind, one of {sorted(KINDS)}")
        if status in ("identified", "partial") and not (block and block.get("content")):
            raise ValueError(f"{fid}: an identified or partial result needs a `fragmentarium` block "
                             "(fields for the Fragmentarium record; see CONVENTIONS.md)")
        if result.get("assisted"):
            plan_revision(root, fid, batch, reader, base, result, outputs)
        if result.get("report"):
            report = readings.text_file(base / result["report"])
            if LOCAL.search(report):
                raise ValueError(f"{fid}: report contains a local path")
            outputs[root / "fragments" / fid / "README.md"] = report.encode()
        identified_on = None
        if status == "identified":
            identified_on = result.get("identified_on", row.get("identified_on") or today)
            if datetime.date.fromisoformat(identified_on) > datetime.date.fromisoformat(today):
                raise ValueError(f"{fid}: identified_on is later than the examination")
        # The page leads with the pair's short title and summary, so a pair must not outlive the result it describes.
        renamed = result["identification"] != row.get("identification")
        if result.get("passages"):
            row["passages"] = result["passages"]
        elif renamed or "passages" in result:
            row.pop("passages", None)
        if status != "identified":
            row.pop("passages", None)
        row.update(status=status, confidence=confidence, identification=result["identification"],
                   note=result["note"], verify=result.get("verify") or row["record"], examined=today,
                   identified_on=identified_on)
        if status == "identified":
            row["kind"] = kind
        else:
            row.pop("kind", None)
        if result.get("fragmentarium"):
            row["fragmentarium"] = result["fragmentarium"]
        if result.get("document"):
            row["document"] = True
        elif "document" in result:
            row.pop("document", None)
        if result.get("thumbnail_canvas") is not None:
            row["thumbnail"] = register.thumbnail(manifest_of(fid, row, cache), result["thumbnail_canvas"])
        citation = result.get("known_from", row.get("known_from"))
        if status != "identified" or citation is None:
            row.pop("known_from", None)
        elif isinstance(citation, str) and citation.strip():
            row["known_from"] = citation
        else:
            raise ValueError(f"{fid}: known_from needs a citation or explicit null")
    outputs[ledger_path] = (json.dumps(ledger, indent=1, ensure_ascii=False) + "\n").encode()
    install(root, outputs)
    for fid in results:
        print(fid, rows[fid]["status"], rows[fid]["confidence"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=Path)
    ap.add_argument("--batch", required=True, help="reading-name prefix, e.g. batch-2026-10-12b")
    ap.add_argument("--reader", default="research reader with the source at hand")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--cache", help="image cache holding manifests (default: the shared image cache)")
    a = ap.parse_args()
    if not a.cache:
        import iiif
        a.cache = str(iiif.cache_dir())
    apply(ROOT, json.loads(a.results.read_text(encoding="utf-8")), a.results.parent, a.batch, a.reader, a.date,
          a.cache)


if __name__ == "__main__":
    main()
