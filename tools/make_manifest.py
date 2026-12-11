#!/usr/bin/env python3
"""ENM build record: build/manifest.json -- every input of one build with its URL, source date, bytes and SHA-256.

Why (runbook ENM-RUNBOOK-WORLD section 7 item 2): downloaded inputs are volatile; the hash proves which bytes a build used,
and the dates on the map (tools/make_style.py) are read from this one record, so provenance and display cannot drift apart.
Inputs: the relief and ground extracts (URL given; date = the planet file's Last-Modified, read live) and every file the
aviation fetch wrote (src/manifest.json carries its date; the openAIP URL pattern is fixed; an OpenFlightMaps region file
is named by its AIRAC cycle there, tools/ofm.py).
Usage: make_manifest.py BUILDDIR RELIEF_URL GROUND_URL
"""
import hashlib, json, subprocess, sys
from email.utils import parsedate_to_datetime
from pathlib import Path

OPENAIP = 'https://s3.openaip.net/openaip-system-exports/'
OURAIRPORTS = 'https://davidmegginson.github.io/ourairports-data/'
OFM = 'https://snapshots.openflightmaps.org/live/{cyc}/ofmx/{r}/latest/isolated/ofmx_{f}.ofmx'


def sha256(path):
    """SHA-256 of a file, read in 16 MB blocks (the stores are tens of GB)."""
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while block := f.read(1 << 24):
            h.update(block)
    return h.hexdigest()


def day(http_date):
    """HTTP Last-Modified ('Fri, 11 Sep 2026 14:58:22 GMT') -> '2026-09-11'; '' when absent."""
    return parsedate_to_datetime(http_date).date().isoformat() if http_date else ''


def last_modified(url):
    """Last-Modified of a remote file by a HEAD request (curl: python.org's Python on the Mac has no root certificates)."""
    head = subprocess.run(['curl', '-sIL', '-m', '60', url], capture_output=True, text=True).stdout
    vals = [l.split(':', 1)[1].strip() for l in head.splitlines() if l.lower().startswith('last-modified:')]
    return vals[-1] if vals else ''


def main(build, relief_url, ground_url):
    """Write BUILDDIR/build/manifest.json and print the input count."""
    b = Path(build)
    inputs = {}
    for name, url in (('relief-world.pmtiles', relief_url), ('ground-world.pmtiles', ground_url)):
        p = b / name
        inputs[name] = {'url': url, 'date': day(last_modified(url)), 'bytes': p.stat().st_size, 'sha256': sha256(p)}
    for key, m in json.loads((b / 'src' / 'manifest.json').read_text()).items():
        if 'error' in m:
            inputs[f'src/{key}'] = {'error': m['error']}
            continue
        p = b / 'src' / key
        name = key.split('/', 1)[1]
        url = (OFM.format(cyc=m.get('airac', ''), r=name[:-5], f=name[:2]) if key.startswith('ofm/') else
               (OPENAIP if key.startswith('openaip/') else OURAIRPORTS) + name)
        inputs[f'src/{key}'] = {'url': url, 'date': day(m.get('date')), 'bytes': p.stat().st_size,
                                'sha256': sha256(p)}
    (b / 'build').mkdir(exist_ok=True)
    (b / 'build' / 'manifest.json').write_text(json.dumps(inputs, indent=1) + '\n')
    print(len(inputs), 'inputs;', sum(1 for v in inputs.values() if 'error' in v), 'failed downloads recorded')


if __name__ == '__main__':
    main(*sys.argv[1:4])
