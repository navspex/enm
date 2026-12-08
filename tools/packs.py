#!/usr/bin/env python3
"""ENM regional packs for AvioVista: zoom 7-11 picture tiles, one pack per zoom-5 square of the world (runbook S6b;
Dale 2026-12-08: "packs 7 to 11", "Building the regional packs is a required step of the runbook").

A pack is one zoom-5 map square (11.25 degrees of longitude; ~1,000 km across at mid latitudes), so every pack holds the same
5,456 tiles, no tile belongs to two packs, and the packs fit the built-in world map edge to edge. Squares that are only open
sea (every zoom-6 tile inside is the plain sea tile of the built-in world map) get no pack.
Each pack: bake.js draws it into its own tile folder, pack_tiles.py packs it, `pmtiles verify` checks it, the folder is
deleted. A pack that already exists is skipped, so a stopped run resumes. One line per pack goes to shots/packs-table.txt.
Usage: packs.py BUILDDIR [x,y x,y ...]   (no squares given = every square with land or aviation, in the order listed)
"""
import math, struct, subprocess, sys, time
from collections import Counter
from pathlib import Path
import tile_stats as ts

Z = 5


def squares(world):
    """Zoom-5 squares holding anything but open sea, read from the built-in world map's zoom-6 tiles (sea repeats byte for byte)."""
    tiles = {}
    with open(world, 'rb') as f:
        h = f.read(127)
        ro, rl, _, _, lo = struct.unpack_from('<5Q', h, 8)
        todo = [(ro, rl)]
        while todo:
            off, ln = todo.pop()
            f.seek(off)
            for tid, o, l, run in ts.directory(f.read(ln), h[97]):
                if run == 0:
                    todo.append((lo + o, l)); continue
                for k in range(run):
                    z, x, y = ts.zxy(tid + k)
                    if z == 6:
                        tiles[(x, y)] = (o, l)
    sea = {v for v, n in Counter(tiles.values()).most_common(3) if n > 50}   # open sea; the top row's sea differs by one edge line
    return sorted({(x // 2, y // 2) for (x, y), v in tiles.items() if v not in sea})


def bbox(x, y):
    """W,S,E,N of a zoom-5 square, pulled in a hair so the baker takes no tile of the neighbours."""
    n, e = 2 ** Z, 1e-7
    lat = lambda yy: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / n))))
    return f'{x / n * 360 - 180 + e},{lat(y + 1) + e},{(x + 1) / n * 360 - 180 - e},{lat(y) - e}'


def label(x, y):
    """Plain name of a square from its corners, e.g. N41-48 W090-079."""
    w, s, e, nn = (float(v) for v in bbox(x, y).split(','))
    ns = lambda v: f"{'N' if v >= 0 else 'S'}{abs(round(v)):02d}"
    ew = lambda v: f"{'E' if v >= 0 else 'W'}{abs(round(v)):03d}"
    return f'{ns(s)}-{ns(nn)[1:]} {ew(w)}-{ew(e)[1:]}'


def main(build, picks):
    """Bake, pack and verify each pack not yet built; append its line to the pack table."""
    build = Path(build)
    todo = [tuple(map(int, p.split(','))) for p in picks] or squares(build / 'pictures-world.pmtiles')
    (build / 'packs').mkdir(exist_ok=True)
    table = build / 'shots' / 'packs-table.txt'
    if not table.exists():
        table.write_text('pack (zoom-5 square x,y)  area             tiles     MB  minutes\n')
    print(f'{len(todo)} packs to check', flush=True)
    for i, (x, y) in enumerate(todo, 1):
        out = build / 'packs' / f'enm-pack-{Z}-{x}-{y}.pmtiles'
        if out.exists():
            continue
        t0, tmp = time.time(), build / f'pics-pack-{x}-{y}'
        subprocess.run(['node', 'web/bake.js', bbox(x, y), '7', '11', str(tmp)], cwd=build, check=True, capture_output=True)
        subprocess.run([sys.executable, '-I', str(Path(__file__).parent / 'pack_tiles.py'), str(tmp), str(out),
                        f'ENM pack {label(x, y)} z7-11'], check=True, capture_output=True)
        subprocess.run(['pmtiles', 'verify', str(out)], check=True, capture_output=True)
        subprocess.run(['rm', '-rf', str(tmp)], check=True)
        n = sum(d['tiles'] for d in ts.stats(out).values())
        line = f'{x},{y}'.ljust(26) + f'{label(x, y):17}{n:6} {out.stat().st_size / 1e6:6.0f} {(time.time() - t0) / 60:8.1f}'
        with table.open('a') as f:
            f.write(line + '\n')
        print(f'[{i}/{len(todo)}] {line}', flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:])
