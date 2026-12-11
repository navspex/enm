#!/usr/bin/env python3
"""ENM stage 2 (homogenize) + aviation tiles: openAIP (all countries) + OurAirports -> one schema -> one vector PMTiles.

Schema (what the approved ENM style reads; Dale approved the Austria look 2026-12-07 12:49):
  airports   name, ident, kind (airport|airfield|glider|heliport|military|ultralight|water|altiport), elev_ft, rank, source
             (rank 1 = OurAirports large_airport, 2 = other airport, 3 = the rest: the style places names lowest rank first)
  airspace   name, kind (CTR|TMA|CTA|ATZ|R|D|P|TMZ|RMZ|TRA|TSA|GLIDING|OTHER...), cls (A-G or ''), lower, upper, source
  navaids    name, ident, kind (VOR|VOR-DME|VORTAC|NDB|DME|TACAN), freq, source
  obstacles  elev_ft, source
  reporting  name, compulsory (1|0), source
Merge rules (runbook section 5; ENM-RUNBOOK-ONE-FORMAT O5): OpenFlightMaps owns each layer it has in its countries (tools/ofm.py,
SRCDIR/ofm/*.ofmx; a region's countries take no openAIP file for that layer); openAIP owns everything else it has; OurAirports
adds airports neither has (no ICAO match and nothing within 1 km). An airport OurAirports calls large_airport is drawn as an
airport from zoom 4 whatever its source calls it (openAIP types Haneda, Narita and Galeao as airfields). Duplicates across
sources (same ident twice; two airports of different sources within 1 km; one navaid ident twice within 5 km) are counted
into the counts file. Every feature carries `source` for the credit line. FIR/UIR/ACC/FIS sectors are dropped (not drawn).
openAIP code tables: api.core.openaip.net/api/system/specs/v1/schema.json (read 2026-12-07). Counts -> <out>.counts.json.
Replaces the Claude Code version of 2026-12-07 08:25 (other schema; kept at claude-scratch/ENM-WORLD/*.bak until the save).
Usage: build_aviation.py SRCDIR OUT.pmtiles [cc,cc,...]   (SRCDIR holds openaip/*.geojson and ourairports/airports.csv)
"""
import csv, json, math, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ofm  # noqa: E402

M2FT = 3.28084
APT_KIND = {0: 'airport', 1: 'glider', 2: 'airfield', 3: 'airport', 4: 'heliport', 5: 'military', 6: 'ultralight',
            7: 'heliport', 9: 'airport', 10: 'water', 11: 'airfield', 12: 'airfield', 13: 'altiport'}      # 8 closed: dropped
ASP_KIND = {0: 'OTHER', 1: 'R', 2: 'D', 3: 'P', 4: 'CTR', 5: 'TMZ', 6: 'RMZ', 7: 'TMA', 8: 'TRA', 9: 'TSA', 13: 'ATZ',
            14: 'MATZ', 17: 'ALERT', 18: 'W', 21: 'GLIDING', 26: 'CTA', 36: 'CTR'}
ASP_DROP = {10, 11, 27, 33}                                        # FIR, UIR, ACC sector, FIS sector
CLASS = {0: 'A', 1: 'B', 2: 'C', 3: 'D', 4: 'E', 5: 'F', 6: 'G'}
NAV_KIND = {0: 'DME', 1: 'TACAN', 2: 'NDB', 3: 'VOR', 4: 'VOR-DME', 5: 'VORTAC', 6: 'VOR', 7: 'VOR-DME', 8: 'VORTAC'}
OA_KIND = {'large_airport': 'airport', 'medium_airport': 'airfield', 'small_airport': 'airfield', 'heliport': 'heliport',
           'seaplane_base': 'water'}


def elev_ft(v):
    """openAIP {value, unit} elevation -> feet (unit 0 = metres, 1 = feet); None when absent."""
    if not isinstance(v, dict) or v.get('value') is None:
        return None
    return round(v['value'] * M2FT) if v.get('unit', 0) == 0 else int(v['value'])


def limit(v):
    """openAIP airspace limit -> chart label: FL95 / 9500 / 2000 AGL / GND (unit 6 = FL, 0 = m, 1 = ft; datum 0 = GND)."""
    if not isinstance(v, dict) or v.get('value') is None:
        return ''
    val, unit, ref = v['value'], v.get('unit', 1), v.get('referenceDatum', 1)
    if unit == 6:
        return f'FL{int(val)}'
    if val == 0 and ref == 0:
        return 'GND'
    ft = round(val * M2FT) if unit == 0 else int(val)
    return f"{ft}{' AGL' if ref == 0 else ''}"


def km(a, b):
    """Rough ground distance in km between two lon/lat points (good to a few % at 1 km)."""
    la = math.radians((a[1] + b[1]) / 2)
    return math.hypot((a[0] - b[0]) * 111.32 * math.cos(la), (a[1] - b[1]) * 110.57)


def feat(geom, minzoom, **props):
    """One GeoJSON feature with empty properties dropped and its tippecanoe minzoom."""
    return {'type': 'Feature', 'geometry': geom, 'tippecanoe': {'minzoom': minzoom},
            'properties': {k: v for k, v in props.items() if v not in (None, '')}}


def load(path):
    """Features of one export file, or [] when openAIP has no such file for that country."""
    return json.loads(path.read_text())['features'] if path.exists() else []


MINZOOM = {'airports': lambda p: 4 if p['kind'] in ('airport', 'military') else (10 if p['kind'] == 'heliport' else 7),
           'airspace': lambda p: 4 if p['kind'] in ('CTR', 'TMA', 'CTA', 'R', 'D', 'P') or p['cls'] in ('B', 'C', 'D') else 7,
           'navaids': lambda p: 5, 'obstacles': lambda p: 9, 'reporting': lambda p: 9}


def ofm_layers(src, L, seen_ident, grid, ccs):
    """OpenFlightMaps regions into L (source OFM); returns {(cc, layer)} it covers, so openAIP skips those files.
    Airports seen in two regions (border fields) are kept once: by ident, else by 1 km. OFMX knows only aerodrome or
    heliport, so an OFM airport takes openAIP's finer kind (airport, military, glider, ultralight, water ...) by ICAO ident
    where openAIP has it: the approved Austria look keeps its airports and military fields."""
    kinds = {p['icaoCode']: APT_KIND[p['type']] for cc in ccs for p in (f['properties'] for f in
             load(src / 'openaip' / f'{cc}_apt.geojson')) if p.get('icaoCode') and p.get('type') in APT_KIND}
    covered, n = set(), {}
    for f in sorted((src / 'ofm').glob('*.ofmx')):
        got = ofm.read(f)
        for layer, items in got.items():
            if items:
                covered |= {(cc.lower(), layer) for cc in ofm.REGIONS[f.stem].split()}
            for geom, p in items:
                if layer == 'airports':
                    xy = geom['coordinates']
                    if (p.get('ident') and p['ident'] in seen_ident) or near(xy, grid):
                        continue
                    if p.get('ident'):
                        seen_ident.add(p['ident'])
                        p['kind'] = kinds.get(p['ident'], p['kind'])
                    grid.setdefault((int(xy[0]), int(xy[1])), []).append(xy)
                L[layer].append(feat(geom, MINZOOM[layer](p), **p, source='OFM'))
                n[layer] = n.get(layer, 0) + 1
    return covered, n


def near(xy, grid, d=1):
    """True when an airport already in the grid lies within d km of xy."""
    x, y = xy
    return any(km((x, y), q) < d for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in grid.get((int(x) + dx, int(y) + dy), []))


def duplicates(L):
    """Cross-source duplicate count: an airport ident twice; airports of different sources within 1 km; a navaid ident twice
    within 5 km (different sources). The proof of ENM-HOMOGENIZE LEFT item 3."""
    out, idents, grid = {'airport_ident': 0, 'airport_1km': 0, 'navaid_5km': 0}, {}, {}
    for f in L['airports']:
        p, xy = f['properties'], f['geometry']['coordinates']
        if p.get('ident'):
            out['airport_ident'] += p['ident'] in idents
            idents[p['ident']] = 1
        cell = (int(xy[0]), int(xy[1]))
        out['airport_1km'] += any(km(xy, q) < 1 and s != p['source'] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                                  for q, s in grid.get((cell[0] + dx, cell[1] + dy), []))
        grid.setdefault(cell, []).append((xy, p['source']))
    nav = {}
    for f in L['navaids']:
        p, xy = f['properties'], f['geometry']['coordinates']
        k = (p.get('ident'), p.get('kind'))
        out['navaid_5km'] += any(km(xy, q) < 5 and s != p['source'] for q, s in nav.get(k, []))
        nav.setdefault(k, []).append((xy, p['source']))
    return out


def main(src, out, only=None):
    """Read OFM and every country's openAIP exports, merge, write the five layers, run tippecanoe, write the counts file."""
    src = Path(src)
    ccs = only or sorted({p.name[:2] for p in (src / 'openaip').glob('*.geojson')})
    L = {k: [] for k in ('airports', 'airspace', 'navaids', 'obstacles', 'reporting')}
    seen_ident, grid = set(), {}
    covered, from_ofm = ofm_layers(src, L, seen_ident, grid, ccs)
    ofm_ident, ofm_grid = set(seen_ident), {k: list(v) for k, v in grid.items()}   # openAIP-to-openAIP stays as before
    ofm_nav = {}
    for f in L['navaids']:
        ofm_nav.setdefault((f['properties'].get('ident'), f['properties'].get('kind')), []).append(f['geometry']['coordinates'])
    files = {'airports': 'apt', 'airspace': 'asp', 'navaids': 'nav', 'obstacles': 'obs', 'reporting': 'rpp'}
    skip = lambda cc, layer: Path('/nonexistent') if (cc, layer) in covered else src / 'openaip' / f'{cc}_{files[layer]}.geojson'
    for cc in ccs:
        for f in load(skip(cc, 'airports')):
            p = f['properties']; t = p.get('type')
            if t not in APT_KIND:
                continue
            kind = APT_KIND[t]; xy = f['geometry']['coordinates'][:2]
            if (p.get('icaoCode') and p['icaoCode'] in ofm_ident) or near(xy, ofm_grid):
                continue                                  # an OFM region's border field, already in
            if p.get('icaoCode'):
                seen_ident.add(p['icaoCode'])
            grid.setdefault((int(xy[0]), int(xy[1])), []).append(xy)
            L['airports'].append(feat(f['geometry'], 4 if kind in ('airport', 'military') else (10 if kind == 'heliport' else 7),
                                      name=(p.get('name') or '').title(), ident=p.get('icaoCode'), kind=kind,
                                      elev_ft=elev_ft(p.get('elevation')), source='openAIP'))
        for f in load(skip(cc, 'airspace')):
            p = f['properties']; t = p.get('type')
            if t in ASP_DROP:
                continue
            kind = ASP_KIND.get(t, 'OTHER'); cls = CLASS.get(p.get('icaoClass'), '')
            strong = kind in ('CTR', 'TMA', 'CTA', 'R', 'D', 'P') or cls in ('B', 'C', 'D')
            L['airspace'].append(feat(f['geometry'], 4 if strong else 7, name=p.get('name'), kind=kind, cls=cls,
                                      lower=limit(p.get('lowerLimit')), upper=limit(p.get('upperLimit')), source='openAIP'))
        for f in load(skip(cc, 'navaids')):
            p = f['properties']
            k = (p.get('identifier'), NAV_KIND.get(p.get('type'), 'VOR'))
            if any(km(f['geometry']['coordinates'], q) < 5 for q in ofm_nav.get(k, [])):
                continue                                  # a beacon an OFM region already gives (Jersey JSY sits in LF)
            L['navaids'].append(feat(f['geometry'], 5, name=(p.get('name') or '').title(), ident=p.get('identifier'),
                                     kind=NAV_KIND.get(p.get('type'), 'VOR'), freq=(p.get('frequency') or {}).get('value'),
                                     source='openAIP'))
        for f in load(skip(cc, 'obstacles')):
            L['obstacles'].append(feat(f['geometry'], 9, elev_ft=elev_ft(f['properties'].get('elevation')), source='openAIP'))
        for f in load(skip(cc, 'reporting')):
            p = f['properties']
            L['reporting'].append(feat(f['geometry'], 9, name=p.get('name'), compulsory=1 if p.get('compulsory') else 0,
                                       source='openAIP'))
    counts = {'countries': len(ccs), 'ofm': from_ofm, 'ofm_covers': sorted(f'{c}:{l}' for c, l in covered),
              'openaip': {k: len(v) - from_ofm.get(k, 0) for k, v in L.items()}}

    added = 0
    isos = {c.upper() for c in ccs}
    csvp = src / 'ourairports' / 'airports.csv'
    for r in csv.DictReader(csvp.open(encoding='utf8')) if csvp.exists() else []:
        if r['type'] not in OA_KIND or (only and r['iso_country'] not in isos):
            continue
        ident = r['icao_code'] or r['gps_code'] or ''
        if ident and ident in seen_ident:
            continue
        x, y = float(r['longitude_deg']), float(r['latitude_deg'])
        if near((x, y), grid):
            continue
        kind = OA_KIND[r['type']]
        L['airports'].append(feat({'type': 'Point', 'coordinates': [x, y]},
                                  4 if r['type'] == 'large_airport' else (10 if kind == 'heliport' else 7),
                                  name=r['name'], ident=ident, kind=kind,
                                  elev_ft=int(float(r['elevation_ft'])) if r['elevation_ft'] else None, source='OurAirports'))
        added += 1
    counts['ourairports_added'] = added
    large = {r['icao_code'] or r['gps_code'] or r['ident'] for r in csv.DictReader(csvp.open(encoding='utf8'))
             if r['type'] == 'large_airport'} if csvp.exists() else set()
    promoted = 0
    for f in L['airports']:
        p = f['properties']
        if p.get('ident') in large and p['kind'] != 'airport':
            p['kind'], f['tippecanoe']['minzoom'] = 'airport', 4
            promoted += 1
        p['rank'] = 1 if p.get('ident') in large else 2 if p['kind'] == 'airport' else 3   # Anchorage over Lake Hood
    counts['promoted_to_airport'] = promoted
    counts['duplicates'] = duplicates(L)
    counts['final'] = {k: len(v) for k, v in L.items()}

    work = Path(out).with_suffix('.work'); work.mkdir(exist_ok=True)
    args = ['tippecanoe', '-o', str(out), '--force', '-q', '-Z4', '-z12', '--no-feature-limit', '--no-tile-size-limit', '-r1',
            '-n', 'ENM aviation', '-A', 'open flightmaps (OFMA); openAIP (CC BY-NC 4.0); OurAirports (public domain)']
    for k, v in L.items():
        fp = work / f'{k}.geojson'
        fp.write_text(json.dumps({'type': 'FeatureCollection', 'features': v}))
        args += ['-L', f'{k}:{fp}']
    subprocess.run(args, check=True)
    for fp in work.iterdir():
        fp.unlink()
    work.rmdir()
    Path(out).with_suffix('.counts.json').write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3].split(',') if len(sys.argv) > 3 else None)
