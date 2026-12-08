#!/usr/bin/env python3
"""ENM style for one build: tools/render/enm-style.json with every source's date filled in from build/manifest.json.

The credit lines and their dates are generated, never typed (G003 (1)-(2); runbook ENM-RUNBOOK-WORLD S3). Dates: relief and
ground = their planet file's date; openAIP = the oldest and newest export dates (one date when they agree); OurAirports =
airports.csv. Source URLs stay placeholders ({RELIEF} {GROUND} {AVIATION}); each page resolves them for where it is served.
Usage: make_style.py BUILDDIR OUT.json
"""
import json, sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / 'render' / 'enm-style.json'


def span(dates):
    """'2026-11-02 to 2026-12-07', or one date when all agree."""
    d = sorted(x for x in dates if x)
    return d[0] if d[0] == d[-1] else f'{d[0]} to {d[-1]}'


def main(build, out):
    """Read the template and the build record, fill the credit dates, write OUT."""
    m = json.loads((Path(build) / 'build' / 'manifest.json').read_text())
    dates = {'relief': m['relief-world.pmtiles']['date'], 'ground': m['ground-world.pmtiles']['date'],
             'openaip': span(v.get('date') for k, v in m.items() if k.startswith('src/openaip/')),
             'ourairports': m['src/ourairports/airports.csv']['date']}
    style = json.loads(TEMPLATE.read_text())
    style['metadata']['enm:credits'] = [c.format(**dates) for c in style['metadata']['enm:credits']]
    style['metadata']['enm:dates'] = dates
    Path(out).write_text(json.dumps(style, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(dates))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
