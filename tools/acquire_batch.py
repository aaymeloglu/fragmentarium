#!/usr/bin/env python3
"""Cache the manifests and first images of selected Fragmentarium records for a research batch.

Downloads at most the requested number of canvases per fragment, sequentially, at
library-native width unless --max-width asks for less, and writes `acquisition.json`
(public source address and size of each image) beside them, with `catalogue.txt`: the
record's summary fields and any full description linked from the record page
(`catalogue.py`), which can already name texts that the title calls unidentified. `tilepacket.py` builds
reading packets from this cache. Canvases the manifest links to another canvas's
image are corrected or refused as `iiif.py` describes; canvases that may show another
record's image get a warning (printed, and kept under `warnings` in `acquisition.json`), and
a server that sends fewer pixels than asked has its image rebuilt from native regions, with
the source entry saying so. Source entries are keyed by `canvas`; entries of canvases beyond
--canvases (added by `iiif.py cache`) are kept on a rerun. The default output is the shared image cache
($FRAGMENTARIUM_IMAGE_DIR or ~/.cache/fragmentarium/images), so images stay available when a library
goes offline. Keep the cache away from readers.
"""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request
import catalogue
import readings
import iiif


def fetch(url, path):
    if path.exists():
        return path.read_bytes()
    response = urllib.request.urlopen(urllib.request.Request(url, headers=iiif.UA), timeout=60)
    data = response.read()
    path.write_bytes(data)
    time.sleep(1)
    return data


def acquire(fid, destination, packet_root, number, count=2, max_width=0):
    folder = destination / fid
    folder.mkdir(parents=True, exist_ok=True)
    url = f'https://fragmentarium.ms/metadata/iiif/{fid}/manifest.json'
    manifest = json.loads(fetch(url, folder / 'manifest.json'))
    def page(address):
        name = 'overview.html' if '/overview/' in address else 'description-' + address.rstrip('/').rsplit('/', 1)[-1] + '.html'
        return fetch(address, folder / name)
    (folder / 'catalogue.txt').write_text(catalogue.record(fid, manifest, fetch=page), encoding='utf-8')
    sources, images, errors, warnings = [], [], [], []
    def size(base):
        info = json.loads(fetch(base + '/info.json', folder / ('info-' + hashlib.sha256(base.encode()).hexdigest()[:12] + '.json')))
        return info['width'], info['height']
    canvases = iiif.canvases_of(manifest, probe=size)
    record = folder / 'acquisition.json'
    earlier = {s.get('canvas'): s for s in json.loads(record.read_text()).get('sources', [])} if record.exists() else {}
    for i, canvas in enumerate(canvases[:count]):
        try:
            base, ext, note = canvas['base'], canvas['ext'], canvas['note']
            if (note or '').startswith('FAULT'):
                raise ValueError(note)
            info = json.loads(fetch(base + '/info.json', folder / f'canvas-{i}-info.json'))
            width, height = info['width'], info['height']
            target_width = min(width, max_width) if max_width else width
            image_url = f'{base}/full/{target_width},/0/{ext}'
            # Include requested width so a cached overview cannot be relabelled
            # as a native-resolution image on a later run.
            path = folder / f'canvas-{i}-w{target_width}.jpg'
            existed = path.exists()
            content = fetch(image_url, path)
            if not content.startswith(b'\xff\xd8'):
                path.unlink()
                raise ValueError('Not a JPEG image')
            try:
                # The server may have sent fewer pixels than asked (BnF caps whole images): rebuild or refuse.
                how = iiif.native(canvas, target_width, path, size=(width, height))
            except Exception:
                if not existed:
                    path.unlink(missing_ok=True)
                raise
            if canvas['warn']:
                warnings.append({'canvas': i, 'warning': canvas['warn'] + ': '
                                 + iiif.declared_against_served(canvas, (width, height))})
            if how.get('warning'):
                warnings.append({'canvas': i, 'warning': how['warning']})
            kept = earlier.get(i, {})
            if existed and 'obtained' not in how and kept.get('requested_width') == target_width:
                sources.append(kept)  # the file is the one that entry describes (it may have been stitched)
            else:
                sources.append({'canvas': i, 'label': canvas['label'], 'source': how['source'],
                                'native_width': width, 'native_height': height, 'requested_width': target_width,
                                **({'obtained': how['obtained']} if how.get('obtained') else {}),
                                **({'note': note} if note else {})})
            images.append(path)
        except Exception as error:
            errors.append({'canvas': i, 'error': str(error)})
    warnings += [{'canvas': i, 'warning': c['warn']} for i, c in enumerate(canvases) if c['warn'] and i >= count]
    for item in warnings:
        print(fid, f"canvas {item['canvas']}:", item['warning'], flush=True)
    # `iiif.py cache` adds the canvases beyond --canvases; a rerun here must not drop their entries.
    sources += [s for i, s in sorted(earlier.items()) if i is not None and i >= count]
    output = {'fragment': fid, 'manifest': url, 'sources': sources, 'errors': errors,
              **({'warnings': warnings} if warnings else {})}
    if images and packet_root:
        packet = packet_root / f'packet-{number:02d}'
        if not packet.exists():
            readings.packet(packet, images)
        else:
            existing = readings.read_packet(packet)
            hashes = [hashlib.sha256(path.read_bytes()).hexdigest() for path in images]
            if hashes != [item['sha256'] for item in existing['images']]:
                raise ValueError('Existing packet has different images; use a fresh packet root')
        output['packet'] = str(packet)
    record.write_text(json.dumps(output, ensure_ascii=False, indent=2)+'\n')
    print(fid, f'{len(images)} images', f'{len(errors)} errors', flush=True)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=None,help='default: the shared image cache (iiif.cache_dir())')
    parser.add_argument('--packets',type=Path,help='also make whole-image packets (tilepacket.py makes better ones)')
    parser.add_argument('--canvases',type=int,default=2)
    parser.add_argument('--max-width',type=int,default=0,
                        help='Overview width cap; 0 (default) preserves native pixels')
    args=parser.parse_args()
    args.output = args.output or iiif.cache_dir()
    if args.canvases < 1 or args.max_width < 0:
        parser.error('--canvases must be positive and --max-width nonnegative')
    if args.packets:
        args.packets.mkdir(parents=True,exist_ok=True)
    failed = False
    for i,fid in enumerate(json.loads(args.selection.read_text()),1):
        try:
            result = acquire(fid,args.output,args.packets,i,args.canvases,args.max_width)
            failed |= bool(result['errors']) or not result['sources']
        except Exception as error:
            failed = True
            print(fid,'FAILED',str(error),flush=True)
    if failed:
        raise SystemExit(1)


if __name__=='__main__': main()
