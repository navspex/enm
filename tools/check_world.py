#!/usr/bin/env python3
"""ENM no-gap check (G005 (4); runbook ENM-RUNBOOK-WORLD S5) -> BUILD/shots/checks.txt. Runs once per phase (G007).

1. Each store passes `pmtiles verify`.
2. Ground: every zoom 0-12 holds all 4^z tiles (the Protomaps planet covers land and sea).
3. Relief and ground: the tile entries in the file equal the "result tile entries" the extract logged from the planet, so
   the cut (no bbox) dropped nothing. Mapterhorn has no ocean tiles; the map's paper colour shows there, as in the planet.
4. Aviation: zooms 4-12, every layer counted (aviation-world.counts.json); no tile over 500 KB (section 7 item 5).
5. openAIP files that never downloaded (src/manifest.json) and the render log's map errors are listed.
Usage: check_world.py BUILDDIR
"""
import json, re, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tile_stats import stats  # noqa: E402

LIMIT = 500_000


def main(build):
    """Run the checks, write shots/checks.txt, exit 1 if any fails."""
    b = Path(build)
    lines, bad = [], 0

    def check(ok, text):
        """Record one PASS/FAIL line; a FAIL counts toward the exit code."""
        nonlocal bad
        bad += not ok
        lines.append(f"{'PASS' if ok else 'FAIL'}  {text}")

    st = {}
    for name in ('relief', 'ground', 'aviation'):
        f = b / f'{name}-world.pmtiles'
        v = subprocess.run(['pmtiles', 'verify', str(f)], capture_output=True, text=True)
        check(v.returncode == 0, f'{name}: pmtiles verify')
        st[name] = stats(f)
        lines.append(f"      {name}: zooms {min(st[name])}-{max(st[name])}, "
                     + ', '.join(f"z{z} {d['tiles']}" for z, d in st[name].items()))
    full = [z for z in range(13) if st['ground'].get(z, {}).get('tiles') != 4 ** z]
    check(not full and max(st['ground']) == 12, f'ground: all 4^z tiles at z0-12{" -- short at z" + str(full) if full else ""}')
    for name in ('relief', 'ground'):
        log = (b / f'{name}.log').read_text()
        want = int(re.search(r'result tile entries (\d+)', log).group(1))
        show = subprocess.run(['pmtiles', 'show', str(b / f'{name}-world.pmtiles')], capture_output=True, text=True).stdout
        have = int(re.search(r'tile entries count: (\d+)', show).group(1))
        check(have == want, f'{name}: {have} tile entries in the file = {want} the planet extract logged')
    av = st['aviation']
    check(min(av) == 4 and max(av) == 12, 'aviation: zooms 4-12')
    big = max(d['max'] for d in av.values())
    check(big <= LIMIT, f'aviation: largest tile {big / 1000:.0f} KB (limit {LIMIT // 1000} KB)')
    counts = json.loads((b / 'aviation-world.counts.json').read_text())
    lines.append(f"      aviation counts: {json.dumps(counts['final'])}; countries {counts['countries']}; "
                 f"OurAirports added {counts['ourairports_added']}")
    missing = [k for k, v in json.loads((b / 'src' / 'manifest.json').read_text()).items() if 'error' in v]
    lines.append(f"NOTE  openAIP files that did not download: {', '.join(missing) or 'none'}")
    rlog = b / 'shots' / 'render.log'
    if rlog.exists():
        errs = [l for l in rlog.read_text().splitlines() if 'ERRORS' in l or 'FAILED' in l]
        check(not errs, f"render: {len(errs)} view(s) with map errors" + ('' if not errs else ': ' + ' / '.join(errs)))
    (b / 'shots').mkdir(exist_ok=True)
    (b / 'shots' / 'checks.txt').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main(sys.argv[1])
