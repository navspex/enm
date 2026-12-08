#!/usr/bin/env python3
"""ENM tile statistics for one PMTiles v3 file, read from its own directories (the pmtiles CLI has no per-zoom stats).

Per zoom: tiles addressed (a run of identical tiles counts each, split at zoom edges), stored bytes of the unique tiles, mean bytes per addressed
tile, and the largest tile with its z/x/y. Used for the aviation 500 KB tile check (runbook S2, section 7 item 5), the
no-gap counts (S5) and the bytes-per-tile table of the picture store (S6). Spec: github.com/protomaps/PMTiles spec/v3.
Usage: tile_stats.py FILE.pmtiles [--json]
"""
import gzip, json, struct, sys


def varints(buf, pos, n):
    """n unsigned LEB128 varints from buf at pos -> (list, new pos)."""
    out = []
    for _ in range(n):
        v = shift = 0
        while True:
            b = buf[pos]; pos += 1
            v |= (b & 0x7F) << shift; shift += 7
            if b < 0x80:
                break
        out.append(v)
    return out, pos


def directory(raw, comp):
    """One PMTiles directory -> list of (tile_id, offset, length, run_length); run_length 0 = a leaf directory."""
    buf = gzip.decompress(raw) if comp == 2 else raw
    (n,), pos = varints(buf, 0, 1)
    ids, pos = varints(buf, pos, n)
    runs, pos = varints(buf, pos, n)
    lens, pos = varints(buf, pos, n)
    offs, pos = varints(buf, pos, n)
    out, tid = [], 0
    for i in range(n):
        tid += ids[i]
        off = offs[i] - 1 if offs[i] else out[-1][1] + out[-1][2]
        out.append((tid, off, lens[i], runs[i]))
    return out


def zoom_of(tid):
    """Zoom of a PMTiles tile id (ids count every tile of the lower zooms first)."""
    z, acc = 0, 0
    while acc + 4 ** z <= tid:
        acc += 4 ** z; z += 1
    return z, tid - acc


def zxy(tid):
    """Tile id -> (z, x, y) on the Hilbert curve the spec uses."""
    z, pos = zoom_of(tid)
    n, x, y, s, t = 1 << z, 0, 0, 1, pos
    while s < n:
        rx = 1 & (t // 2); ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx; y += s * ry; t //= 4; s *= 2
    return z, x, y


def stats(path):
    """Walk the root and every leaf directory; return the per-zoom table."""
    with open(path, 'rb') as f:
        h = f.read(127)
        if h[:7] != b'PMTiles' or h[7] != 3:
            raise SystemExit(f'{path}: not a PMTiles v3 file')
        root_off, root_len, _, _, leaf_off = struct.unpack_from("<5Q", h, 8)
        comp = h[97]
        z = {}
        seen = set()
        todo = [(root_off, root_len)]
        while todo:
            off, ln = todo.pop()
            f.seek(off); entries = directory(f.read(ln), comp)
            for tid, o, l, run in entries:
                if run == 0:
                    todo.append((leaf_off + o, l)); continue
                zz, pos = zoom_of(tid)
                first = True
                while run:                      # a run of identical tiles may cross into the next zoom: split it
                    n = min(run, 4 ** zz - pos)
                    d = z.setdefault(zz, {'tiles': 0, 'addressed_bytes': 0, 'stored_bytes': 0, 'max': 0, 'max_tile': ''})
                    d['tiles'] += n; d['addressed_bytes'] += l * n
                    if first and o not in seen:
                        seen.add(o); d['stored_bytes'] += l
                    if first and l > d['max']:
                        d['max'] = l; d['max_tile'] = '{}/{}/{}'.format(*zxy(tid))
                    run -= n; zz += 1; pos = 0; first = False
    for d in z.values():
        d['mean'] = round(d['addressed_bytes'] / d['tiles'])
    return dict(sorted(z.items()))


if __name__ == '__main__':
    t = stats(sys.argv[1])
    if '--json' in sys.argv:
        print(json.dumps(t, indent=1))
    else:
        print('zoom      tiles   stored MB  mean B/tile  largest B  largest tile')
        for zz, d in t.items():
            print(f"{zz:4} {d['tiles']:10} {d['stored_bytes'] / 1e6:11.1f} {d['mean']:12} {d['max']:10}  {d['max_tile']}")
