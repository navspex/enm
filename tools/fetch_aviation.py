#!/usr/bin/env python3
"""ENM stage 1 (aviation): download openAIP world exports (apt/asp/nav/obs GeoJSON) and OurAirports CSVs.

openAIP: the exports page (www.openaip.net/data/exports; page count read live, 206 on 2026-12-07) hands out signed links that need no key; the Google
bucket is requester-pays and is not used. Each file's Last-Modified becomes its source date (manifest.json).
Usage: fetch_aviation.py OUTDIR [cc,cc,...|all] [THREADS]   (country codes, default all; THREADS default 8 -- use 2 for a gentle
re-fetch of files the export server reset in a burst, as on 2026-12-07)
"""
import html, json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TYPES = "apt|asp|nav|obs|rpp"


def get(url, timeout=180, tries=4):
    """curl, not urllib: python.org's Python on the Mac ships without root certificates.
    Retries a dropped connection (curl 56 seen 2026-12-07 on cd_apt) up to `tries` times before failing the run."""
    for n in range(tries):
        p = subprocess.run(["curl", "-sSL", "--fail", "-D", "-", "-m", str(timeout), url], capture_output=True)
        if not p.returncode:
            break
        time.sleep(2 * (n + 1))
    if p.returncode:
        raise RuntimeError(f"curl {p.returncode}: {url.split('?')[0]}")
    head, _, body = p.stdout.rpartition(b"\r\n\r\n")
    hdrs = {}
    for line in head.split(b"\r\n")[1:]:
        k, _, v = line.partition(b": ")
        hdrs[k.decode().title()] = v.decode()
    return body, hdrs


def links(threads=8):
    """Every country export link on the exports page. The page count is read from page 1 (`totalPages`): it was a fixed
    104 until 2026-12-07, when the list had grown to 206 pages and every country after "ms" was silently left out."""
    def page(n):
        """The text of exports page n."""
        return get(f"https://www.openaip.net/data/exports?page={n}")[0].decode("utf8", "replace")
    first = page(1)
    pages = int(re.search(r"totalPages\D{0,4}(\d+)", first).group(1))
    print("exports page count", pages, flush=True)
    out = {}
    with ThreadPoolExecutor(threads) as ex:
        for t in [first, *ex.map(page, range(2, pages + 1))]:
            for u in re.findall(r"https://s3\.openaip\.net/openaip-system-exports/[^\"'\s<>]+", t):
                u = html.unescape(u)
                name = u.split("?")[0].rsplit("/", 1)[1]
                if re.fullmatch(rf"[a-z]{{2}}_({TYPES})\.geojson", name):
                    out[name] = u
    return out


def main(outdir, only=None, threads=8):
    """Fetch every (or the named) country's openAIP files and OurAirports into OUTDIR; a file the server refuses is logged SKIPPED."""
    out = Path(outdir)
    (out / "openaip").mkdir(parents=True, exist_ok=True)
    (out / "ourairports").mkdir(parents=True, exist_ok=True)
    manifest = {}
    urls = links(threads)
    if only:
        urls = {n: u for n, u in urls.items() if n[:2] in only}

    def dl(item):
        """One export file; a file that still fails after the retries is logged in the manifest, not fatal
        (cu_apt reset 4 times on 2026-12-07 and stopped the whole world fetch)."""
        name, u = item
        try:
            body, h = get(u)
        except RuntimeError as e:
            print("SKIPPED", name, e, flush=True)
            return name, {"error": str(e)}
        (out / "openaip" / name).write_bytes(body)
        return name, {"bytes": len(body), "date": h.get("Last-Modified", "")}
    with ThreadPoolExecutor(threads) as ex:
        for name, m in ex.map(dl, sorted(urls.items())):
            manifest[f"openaip/{name}"] = m
    for f in ("airports", "navaids", "runways", "airport-frequencies"):
        body, h = get(f"https://davidmegginson.github.io/ourairports-data/{f}.csv")
        (out / "ourairports" / f"{f}.csv").write_bytes(body)
        manifest[f"ourairports/{f}.csv"] = {"bytes": len(body), "date": h.get("Last-Modified", "")}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(len(manifest), "files; openAIP", sum(1 for k in manifest if k.startswith("openaip/")))


if __name__ == "__main__":
    cc = sys.argv[2] if len(sys.argv) > 2 else "all"
    main(sys.argv[1], None if cc == "all" else cc.split(","), int(sys.argv[3]) if len(sys.argv) > 3 else 8)
