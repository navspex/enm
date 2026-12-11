#!/usr/bin/env python3
"""ENM OpenFlightMaps (OFM): fetch the OFMX snapshot of every OFM region and read it into the ENM aviation schema
(runbook ENM-RUNBOOK-ONE-FORMAT O5, ENM-HOMOGENIZE LEFT item 1: "OFM wins in its countries").

Where it comes from (opened 2026-12-10): one file per region, https://snapshots.openflightmaps.org/live/<AIRAC>/ofmx/<region>/
latest/isolated/ofmx_<first two letters>.ofmx (pattern from github.com/RISCfuture/SwiftAIXM AIXMDownloader.swift; Austria
answered 200, 15.6 MB). Regions and their countries: gitlab.com/openflightmaps/ofmx wiki "Regions" (the ones not marked
under construction) and SwiftAIXM AIXMSource.swift. Format: the same wiki (Airspace, Airport, Navigational-Aid, Snapshot):
OFMX is AIXM 4.5 -- Ase airspace + Abd border of Avx vertices (GRC straight, CWA/CCA arc round geoLatArc/geoLongArc, FNT
along the Gbr border named), Adg ties a CLASS layer (class and limits) to the airspace whose shape it shares.
Licence (openflightmaps.org/about and /faq, opened 2026-12-10): any use incl. commercial, free; OFM always credited; the
app gives users a way to report errors (ENM-DISPLAY's "report a map data error" control).
Usage: ofm.py fetch SRCDIR      (downloads into SRCDIR/ofm and adds each file's date to SRCDIR/manifest.json)
"""
import datetime as dt, json, math, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path

REGIONS = {'ebbu': 'BE LU', 'ed': 'DE', 'efin': 'FI', 'ehaa': 'NL', 'ekdk': 'DK', 'epww': 'PL', 'esaa': 'SE', 'fa': 'ZA',
           'fywh': 'NA', 'lbsr': 'BG', 'ldzo': 'HR', 'lf': 'FR', 'lggg': 'GR', 'lhcc': 'HU', 'li': 'IT', 'ljla': 'SI',
           'lkaa': 'CZ', 'lmmm': 'MT', 'lovv': 'AT', 'lrbb': 'RO', 'lsas': 'CH', 'lzbb': 'SK'}
ASP_KIND = {'CTR': 'CTR', 'TMA': 'TMA', 'CTA': 'CTA', 'ATZ': 'ATZ', 'R': 'R', 'D': 'D', 'P': 'P', 'TMZ': 'TMZ', 'RMZ': 'RMZ',
            'TRA': 'TRA', 'TSA': 'TSA', 'GLDR': 'GLIDING', 'HPGLDR': 'GLIDING', 'NRA': 'OTHER', 'MATZ': 'MATZ'}
# dropped, as openAIP's FIR/UIR/ACC/FIS are: SECTOR, FIR, UIR, CLASS (a class layer, read through Adg), DRAFT, and DRA
# (drone restricted areas: not on a VFR chart; the approved Austria look has none).
M2FT = 3.28084


def airac(day=None):
    """AIRAC cycle id in force on `day` (YYNN): cycles are 28 days from 2020-01-02 (2001); 2026-12-24 starts 2613."""
    d, y, n, day = dt.date(2020, 1, 2), 2020, 1, day or dt.date.today()
    while d + dt.timedelta(28) <= day:
        d += dt.timedelta(28); n += 1
        if d.year != y:
            y, n = d.year, 1
    return f'{y % 100:02d}{n:02d}'


def fetch(src):
    """Download every region's snapshot for the cycle in force; record bytes and Last-Modified in manifest.json."""
    src, cyc = Path(src), airac()
    (src / 'ofm').mkdir(parents=True, exist_ok=True)
    man = json.loads((src / 'manifest.json').read_text()) if (src / 'manifest.json').exists() else {}
    for r in REGIONS:
        name = f'ofmx_{r[:2]}.ofmx'
        url = f'https://snapshots.openflightmaps.org/live/{cyc}/ofmx/{r}/latest/isolated/{name}'
        out = src / 'ofm' / f'{r}.ofmx'
        p = subprocess.run(['curl', '-sSfL', '-m', '600', '-D', '-', '-o', str(out), url], capture_output=True, text=True)
        if p.returncode:
            print('SKIPPED', r, p.stderr.strip(), flush=True)
            man[f'ofm/{r}.ofmx'] = {'error': p.stderr.strip()}
            continue
        lm = next((l.split(': ', 1)[1].strip() for l in p.stdout.splitlines() if l.lower().startswith('last-modified')), '')
        man[f'ofm/{r}.ofmx'] = {'bytes': out.stat().st_size, 'date': lm, 'airac': cyc}
        print(r, out.stat().st_size, lm, flush=True)
    (src / 'manifest.json').write_text(json.dumps(man, indent=1))


def deg(s):
    """OFMX '47.20891953N' / '009.65979003E' -> signed degrees."""
    s = s.strip()
    return float(s[:-1]) * (-1 if s[-1] in 'SW' else 1)


def pos(e, lat='geoLat', lon='geoLong'):
    """[lon, lat] of an element's geoLat / geoLong children."""
    return [deg(e.findtext(lon)), deg(e.findtext(lat))]


def arc(a, b, c, cw):
    """Points from a to b round centre c (clockwise when cw), one every ~5 degrees; a flat-earth arc, good at chart scale."""
    k = math.cos(math.radians(c[1]))
    ang = lambda p: math.atan2(p[1] - c[1], (p[0] - c[0]) * k)
    r = math.hypot((a[0] - c[0]) * k, a[1] - c[1])
    t0, t1 = ang(a), ang(b)
    sweep = (t0 - t1) % (2 * math.pi) if cw else (t1 - t0) % (2 * math.pi)
    sweep = sweep or 2 * math.pi                                          # a full circle starts and ends on one point
    n = max(2, int(math.degrees(sweep) / 5))
    return [[c[0] + r * math.cos(t) / k, c[1] + r * math.sin(t)]
            for t in (t0 + (-1 if cw else 1) * sweep * i / n for i in range(n))]


def along(border, a, b):
    """The border's points from the one nearest a to the one nearest b (the FNT stretch)."""
    near = lambda p: min(range(len(border)), key=lambda i: (border[i][0] - p[0]) ** 2 + (border[i][1] - p[1]) ** 2)
    i, j = near(a), near(b)
    return border[i:j + 1] if i <= j else border[j:i + 1][::-1]


def ring(abd, borders):
    """Closed lon/lat ring of one Abd: straight legs, arcs and border stretches."""
    vx = abd.findall('Avx')
    pts = []
    for n, v in enumerate(vx):
        p, t = pos(v), v.findtext('codeType')
        q = pos(vx[(n + 1) % len(vx)])
        if t in ('CWA', 'CCA') and v.find('geoLatArc') is not None:
            pts += arc(p, q, pos(v, 'geoLatArc', 'geoLongArc'), t == 'CWA')
        elif t == 'FNT' and v.findtext('GbrUid/txtName') in borders:
            pts += along(borders[v.findtext('GbrUid/txtName')], p, q)[:-1] or [p]
        else:
            pts.append(p)
    return pts + pts[:1] if len(pts) >= 3 else None


def limit(e, side):
    """OFMX vertical limit -> chart label as build_aviation.limit gives it: FL95 / 9500 / 2000 AGL / GND."""
    val, uom, code = (e.findtext(f'{k}DistVer{side}') for k in ('val', 'uom', 'code'))
    if val is None:
        return ''
    v = float(val)
    if uom == 'FL' or code == 'STD':
        return f'FL{int(v)}'
    if v == 0 and code == 'HEI':
        return 'GND'
    ft = round(v * M2FT) if uom == 'M' else int(v)
    return f"{ft}{' AGL' if code == 'HEI' else ''}"


def feet(e, side):
    """A vertical limit in feet, to sort class layers (FL x 100; metres converted; none = 0)."""
    val, uom = e.findtext(f'valDistVer{side}'), e.findtext(f'uomDistVer{side}')
    v = float(val) if val else 0
    return v * 100 if uom == 'FL' else v * M2FT if uom == 'M' else v


def read(path):
    """One region file -> {'airports': [...], 'airspace': [...], 'navaids': [...], 'reporting': [...], 'obstacles': [...]}
    as (geometry, props) pairs in the ENM schema (build_aviation.feat adds minzoom and source)."""
    root = ET.parse(path).getroot()
    out = {k: [] for k in ('airports', 'airspace', 'navaids', 'reporting', 'obstacles')}
    pt = lambda p: {'type': 'Point', 'coordinates': p}
    for a in root.iter('Ahp'):
        t = a.findtext('codeType')
        kind = 'heliport' if t == 'HP' else 'airfield'
        if 'GLIDER' in (a.findtext('txtName') or '').upper() or 'SEGELFLUG' in (a.findtext('txtName') or '').upper():
            kind = 'glider'
        el = a.findtext('valElev')
        out['airports'].append((pt(pos(a)), {'name': (a.findtext('txtName') or '').title(),
                                              'ident': a.findtext('codeIcao') or a.findtext('AhpUid/codeId'), 'kind': kind,
                                              'elev_ft': round(float(el) * (M2FT if a.findtext('uomDistVer') == 'M' else 1))
                                              if el and el.strip() else None}))
    borders = {g.findtext('GbrUid/txtName'): [pos(v) for v in g.findall('Gbv')] for g in root.iter('Gbr')}
    ases = {e.find('AseUid').get('mid'): e for e in root.iter('Ase')}
    layers = {}                                           # airspace mid -> its CLASS layers (class and limits), e.g. E, D, C
    for g in root.iter('Adg'):
        same, cls = g.find('AseUidSameExtent'), g.find('AdgUid/AseUid')
        if same is not None and cls is not None and cls.get('mid') in ases:
            layers.setdefault(same.get('mid'), []).append(ases[cls.get('mid')])
    for b in root.iter('Abd'):
        a = ases.get(b.find('AbdUid/AseUid').get('mid'))
        if a is None or a.findtext('AseUid/codeType') not in ASP_KIND:
            continue
        r = ring(b, borders)
        if not r:
            continue
        ls = sorted(layers.get(a.find('AseUid').get('mid'), []), key=lambda e: feet(e, 'Lower'))
        low, high = (a, a) if a.findtext('codeClass') or a.findtext('valDistVerUpper') or not ls else (ls[0], ls[-1])
        out['airspace'].append(({'type': 'Polygon', 'coordinates': [r]},   # the class a VFR pilot meets first: lowest layer
                                {'name': a.findtext('txtName'), 'kind': ASP_KIND[a.findtext('AseUid/codeType')],
                                 'cls': low.findtext('codeClass') or '', 'lower': limit(low, 'Lower'),
                                 'upper': limit(high, 'Upper')}))
    dme_of = {d.find('VorUid').get('mid') for d in root.iter('Dme') if d.find('VorUid') is not None}
    tcn_of = {d.find('VorUid').get('mid') for d in root.iter('Tcn') if d.find('VorUid') is not None}
    for tag, kind in (('Vor', 'VOR'), ('Ndb', 'NDB'), ('Dme', 'DME'), ('Tcn', 'TACAN')):
        for v in root.iter(tag):
            uid = v.find(f'{tag}Uid')
            if tag in ('Dme', 'Tcn') and v.find('VorUid') is not None:
                continue                                  # the DME / TACAN half of a VOR-DME / VORTAC
            k = kind
            if tag == 'Vor':
                k = 'VORTAC' if uid.get('mid') in tcn_of else 'VOR-DME' if uid.get('mid') in dme_of else 'VOR'
            f = v.findtext('valFreq')
            out['navaids'].append((pt(pos(uid)), {'name': (v.findtext('txtName') or '').title(), 'ident': uid.findtext('codeId'),
                                                  'kind': k, 'freq': f.strip() if f else None}))
    for d in root.iter('Dpn'):
        t = d.findtext('codeType')
        if t in ('VFR-MRP', 'VFR-RP'):
            out['reporting'].append((pt(pos(d.find('DpnUid'))), {'name': d.findtext('txtName') or d.findtext('DpnUid/codeId'),
                                                                 'compulsory': 1 if t == 'VFR-MRP' else 0}))
    for o in root.iter('Obs'):
        el = o.findtext('valElev')
        out['obstacles'].append((pt(pos(o.find('ObsUid'))), {'elev_ft': round(float(el) * (M2FT if o.findtext('uomDistVer') == 'M'
                                                                                             else 1)) if el else None}))
    return out


if __name__ == '__main__':
    if sys.argv[1] == 'fetch':
        fetch(sys.argv[2])
    else:
        print(json.dumps({k: len(v) for k, v in read(sys.argv[1]).items()}))
