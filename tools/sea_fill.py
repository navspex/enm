#!/usr/bin/env python3
"""ENM sea fill: the plain sea picture at zoom 7-11 for every zoom-5 square that has no pack (open sea), as one PMTiles file
for `pmtiles merge` (runbook ENM-RUNBOOK-ONE-FORMAT O4). Without it the one world base file would hold no tile over open
sea from zoom 7, and a map zoomed in over the ocean would show a hole.

Why one tile does: the plain sea picture is byte for byte the same at every zoom (1,026 bytes, the most common tile of the
base z3-6 and of the packs' z7-11, checked 2026-12-10), because sea is one flat colour in the bake style. It is taken from
the base file's zoom-6 tiles. The squares are the ones packs.py skips: every zoom-5 square minus packs.squares() (read from
the same built-in world map packs.py read). Written as MBTiles with one stored picture and a row per tile (a view), then
`pmtiles convert`, which stores the picture once.
Usage: sea_fill.py BUILDDIR BASE_Z0_6.pmtiles OUT.pmtiles
"""
import sqlite3, struct, subprocess, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packs, tile_stats as ts  # noqa: E402


def sea_tile(path):
    """Bytes of the most common zoom-6 tile of a base file (the plain sea)."""
    with open(path, 'rb') as f:
        h = f.read(127)
        ro, rl, _, _, lo, _, do = struct.unpack_from('<7Q', h, 8)
        todo, seen = [(ro, rl)], Counter()
        while todo:
            off, ln = todo.pop()
            f.seek(off)
            for tid, o, l, run in ts.directory(f.read(ln), h[97]):
                if run == 0:
                    todo.append((lo + o, l)); continue
                if ts.zxy(tid)[0] == 6:
                    seen[(o, l)] += run
        (o, l), _ = seen.most_common(1)[0]
        f.seek(do + o)
        return f.read(l)


def main(build, base, out):
    """Write OUT: the sea picture at z7-11 over every square without a pack; print squares and tiles."""
    land = set(packs.squares(Path(build) / 'pictures-world.pmtiles'))
    sea = [(x, y) for x in range(32) for y in range(32) if (x, y) not in land]
    mb = Path(out).with_suffix('.mbtiles')
    mb.unlink(missing_ok=True)
    db = sqlite3.connect(mb)
    db.executescript('CREATE TABLE metadata (name TEXT, value TEXT); CREATE TABLE images (tile_id INTEGER, tile_data BLOB);'
                     'CREATE TABLE map (zoom_level INTEGER, tile_column INTEGER, tile_row INTEGER, tile_id INTEGER);'
                     'CREATE UNIQUE INDEX map_zxy ON map (zoom_level, tile_column, tile_row);'   # convert asks tile by tile
                     'CREATE UNIQUE INDEX images_id ON images (tile_id);'
                     'CREATE VIEW tiles AS SELECT zoom_level, tile_column, tile_row, tile_data FROM map JOIN images USING (tile_id);')
    db.execute('INSERT INTO images VALUES (1, ?)', (sea_tile(base),))
    n = 0
    for z in range(7, 12):
        k = 2 ** (z - 5)
        rows = [(z, x * k + i, (1 << z) - 1 - (y * k + j), 1) for x, y in sea for i in range(k) for j in range(k)]
        db.executemany('INSERT INTO map VALUES (?,?,?,?)', rows)
        n += len(rows)
    meta = {'name': 'ENM sea fill z7-11', 'format': 'webp', 'type': 'baselayer', 'minzoom': 7, 'maxzoom': 11,
            'bounds': '-180,-85.051129,180,85.051129'}
    db.executemany('INSERT INTO metadata VALUES (?,?)', [(k, str(v)) for k, v in meta.items()])
    db.commit(); db.close()
    subprocess.run(['pmtiles', 'convert', str(mb), str(out)], check=True, capture_output=True)
    mb.unlink()
    print(f'{len(sea)} sea squares, {n} tiles')


if __name__ == '__main__':
    main(*sys.argv[1:4])
