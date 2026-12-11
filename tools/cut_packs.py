#!/usr/bin/env python3
"""ENM packs for the app, cut from the one world base file (runbook ENM-RUNBOOK-ONE-FORMAT O6): one pack per zoom-5 square
with land (the squares packs.py baked), zoom 7-11, by `pmtiles extract --bbox --minzoom=7`, so the app's packs are the same
tiles as the base, one look. Each pack is verified; packs.json lists square, area, tiles, bytes and sha256.
Usage: cut_packs.py BUILDDIR BASE.pmtiles OUTDIR
"""
import hashlib, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packs, tile_stats as ts  # noqa: E402


def sha256(path):
    """SHA-256 of a file, 16 MB at a time."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while b := f.read(1 << 24):
            h.update(b)
    return h.hexdigest()


def main(build, base, outdir):
    """Cut, verify and list every land pack; print the byte total."""
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for x, y in packs.squares(Path(build) / 'pictures-world.pmtiles'):
        f = out / f'enm-pack-{packs.Z}-{x}-{y}.pmtiles'
        if not f.exists():
            subprocess.run(['pmtiles', 'extract', str(base), str(f), f'--bbox={packs.bbox(x, y)}', '--minzoom=7', '-q'],
                           check=True, capture_output=True)
        subprocess.run(['pmtiles', 'verify', str(f)], check=True, capture_output=True)
        rows.append({'square': f'{x},{y}', 'area': packs.label(x, y), 'file': f.name,
                     'tiles': sum(d['tiles'] for d in ts.stats(f).values()), 'bytes': f.stat().st_size, 'sha256': sha256(f)})
    (out / 'packs.json').write_text(json.dumps(rows, indent=1) + '\n')
    print(f"{len(rows)} packs, {sum(r['bytes'] for r in rows)} bytes, {sum(r['tiles'] for r in rows)} tiles")


if __name__ == '__main__':
    main(*sys.argv[1:4])
