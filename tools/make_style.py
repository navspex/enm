#!/usr/bin/env python3
"""ENM style for one build: tools/render/enm-style.json with every source's date filled in from build/manifest.json.

The credit lines and their dates are generated, never typed (G003 (1)-(2); runbook ENM-RUNBOOK-WORLD S3). Dates: relief and
ground = their planet file's date; openAIP and OpenFlightMaps = the oldest and newest file dates (one date when they
agree); OurAirports = airports.csv. Source URLs stay placeholders ({RELIEF} {GROUND} {AVIATION}); each page resolves them for where it is served.
With --bake it writes the bake style instead (runbook ENM-RUNBOOK-ONE-FORMAT O1): every symbol (text/icon) layer and every
aviation layer taken out, and the aviation source with them, so the base pictures carry relief and ground only; names and
aviation are drawn live from the overlay.
Usage: make_style.py BUILDDIR OUT.json [--bake]
"""
import json, sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / 'render' / 'enm-style.json'


def span(dates):
    """'2026-11-02 to 2026-12-07', or one date when all agree."""
    d = sorted(x for x in dates if x)
    return '' if not d else d[0] if d[0] == d[-1] else f'{d[0]} to {d[-1]}'


def bake(style):
    """The bake style: drop every symbol layer and every layer of the aviation source (and that source); print before -> after."""
    av = [k for k, v in style['sources'].items() if v.get('url') == '{AVIATION}']
    n = len(style['layers'])
    style['layers'] = [l for l in style['layers'] if l['type'] != 'symbol' and l.get('source') not in av]
    for k in av:
        del style['sources'][k]
    print(f'bake style: layers {n} -> {len(style["layers"])}', file=sys.stderr)
    return style


def main(build, out, *flags):
    """Read the template and the build record, fill the credit dates, write OUT (the bake style with --bake)."""
    m = json.loads((Path(build) / 'build' / 'manifest.json').read_text())
    dates = {'relief': m['relief-world.pmtiles']['date'], 'ground': m['ground-world.pmtiles']['date'],
             'openaip': span(v.get('date') for k, v in m.items() if k.startswith('src/openaip/')),
             'ofm': span(v.get('date') for k, v in m.items() if k.startswith('src/ofm/')),
             'ourairports': m['src/ourairports/airports.csv']['date']}
    style = json.loads(TEMPLATE.read_text())
    style['metadata']['enm:credits'] = [c.format(**dates) for c in style['metadata']['enm:credits']]
    style['metadata']['enm:dates'] = dates
    if '--bake' in flags:
        style = bake(style)
    Path(out).write_text(json.dumps(style, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(dates))


if __name__ == '__main__':
    main(*sys.argv[1:])
