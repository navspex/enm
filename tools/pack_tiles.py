#!/usr/bin/env python3
"""ENM picture store: a folder of z/x/y.webp tiles (tools/render/bake.js) -> one PMTiles file (runbook ENM-RUNBOOK-WORLD S6).

Goes through MBTiles (Python's own sqlite3; rows flipped to the TMS y it uses) and `pmtiles convert`, so no new tool is needed.
Prints average bytes per tile per zoom for the size table.
Usage: pack_tiles.py TILEDIR OUT.pmtiles NAME
"""
import json, math, sqlite3, subprocess, sys
from pathlib import Path


def corner(x, y, z):
    """North-west corner (lon, lat) of tile x, y at zoom z (Web Mercator)."""
    k = 2 ** z
    return x / k * 360 - 180, math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / k))))


def main(tiledir, out, name):
    """Pack every tile, record zooms and the area it covers (bounds, from its top-zoom tiles), convert, print bytes per zoom."""
    tiles = sorted(Path(tiledir).glob('*/*/*.webp'))
    mb = Path(out).with_suffix('.mbtiles')
    mb.unlink(missing_ok=True)
    db = sqlite3.connect(mb)
    db.execute('CREATE TABLE metadata (name TEXT, value TEXT)')
    db.execute('CREATE TABLE tiles (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_data BLOB)')
    per = {}
    for t in tiles:
        z, x, y = int(t.parent.parent.name), int(t.parent.name), int(t.stem)
        data = t.read_bytes()
        db.execute('INSERT INTO tiles VALUES (?,?,?,?)', (z, x, (1 << z) - 1 - y, data))
        n, b = per.get(z, (0, 0)); per[z] = (n + 1, b + len(data))
    zt = max(per); xs = [int(t.parent.name) for t in tiles if t.parent.parent.name == str(zt)]
    ys = [int(t.stem) for t in tiles if t.parent.parent.name == str(zt)]
    w, n = corner(min(xs), min(ys), zt); e, s_ = corner(max(xs) + 1, max(ys) + 1, zt)
    meta = {'name': name, 'format': 'webp', 'type': 'baselayer', 'minzoom': min(per), 'maxzoom': zt,
            'bounds': f'{w:.6f},{s_:.6f},{e:.6f},{n:.6f}', 'center': f'{(w + e) / 2:.6f},{(s_ + n) / 2:.6f},{min(per)}',
            'attribution': 'ENM: Mapterhorn/Copernicus, OpenStreetMap contributors, Protomaps, openAIP (CC BY-NC 4.0), OurAirports'}
    db.executemany('INSERT INTO metadata VALUES (?,?)', [(k, str(v)) for k, v in meta.items()])
    db.commit(); db.close()
    subprocess.run(['pmtiles', 'convert', str(mb), str(out)], check=True, capture_output=True)
    mb.unlink()
    table = {z: {'tiles': n, 'mean_bytes': round(b / n)} for z, (n, b) in sorted(per.items())}
    print(json.dumps(table))


if __name__ == '__main__':
    main(*sys.argv[1:4])
