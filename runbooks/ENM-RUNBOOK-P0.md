# ENM RUNBOOK -- PHASE 0: PROVE THE RECIPE (Europe), then the world
Runbook starter for the next session. Written 2026-12-06 (SIMULATOR chat) on Dale's order 15:48: "Plan the best way to acquire,
process, and homogenize all of the agreed sources into a lightweight, accurate, visually pleasing Aviation Navigation MAP product,
for both Aviovista AND Pilotools. Save the plan as a runbook starter to use next session." Rulings it obeys: enm G000-G007
(memory/goals/enm.md). Machine: TUF (SIMULATOR is not a build platform). Scratch: D:\claude-scratch\<job>. Every source fact below was
opened live 2026-12-06 and is marked VERIFIED; anything else is marked LIKELY or UNCERTAIN.

## 0. THE SHAPE OF THE PRODUCT (settled with Dale 12:20-12:27)
Three stores, all PMTiles, the format AvioVista already reads on the Pi and Pilotools can read straight off a web server:
- RELIEF: one world height grid (terrarium-encoded WebP tiles). Hillshade, tint and (optional) contours are drawn FROM it.
- GROUND: OSM/Overture coastlines, water, borders, cities, major roads -- vector tiles, cut to the pan-drag zooms.
- AVIATION: airports, airspace, navaids, obstacles (airways/intersections where a source has them) -- vector tiles, one schema.
Then ONE DRAWN PICTURE STORE (the sectional's twin) for AvioVista's flat map on the Pi, baked on TUF from the three above; Pilotools
may draw from the same pictures or from the vectors live. "Grid for hills, vectors for lines, pictures for the Pi."

## 1. FINDINGS THAT CHANGE THE PLAN (research 2026-12-06)
1. RELIEF IS ALREADY TILED FOR US. Mapterhorn (mapterhorn.com; maintained by Oliver Wipfli; admins Brandon Liu of Protomaps and
   Sascha Brawer) publishes a free planet terrain mosaic as ONE PMTiles: https://download.mapterhorn.com/planet.pmtiles (zoom 0-12),
   terrarium-encoded 512-px WebP, plus zoom 13-17 archives per tile (download_urls.json lists them), Cloudflare-hosted. Its global
   base is COPERNICUS GLO-30 (attribution.json entry "COPERNICUS GLO-30", licence "COPERNICUS full, free and open license") with ~190
   national higher-resolution DEMs on top (mostly CC BY 4.0 / open-government licences; US entries public domain). VERIFIED.
   -> Dale's chosen relief source (Copernicus) stays the base; Mapterhorn is that source already cut, with better data where it
   exists. SAVES Phase 3.1 almost entirely. NOT YET VERIFIED: the licence of Mapterhorn's own tiles (site states "Code: BSD-3" and
   "Terrain data: various open-data sources"; no tile licence line, no commercial-use statement). FIRST ACT OF THE RUN: read
   https://github.com/mapterhorn (LICENSE / README) and attribution.json in full; if the tiles are not clearly free for a paid app,
   fall back to cutting Copernicus ourselves (section 4, step B2 alt). The openAIP community itself pointed at Mapterhorn for a
   world DEM (openAIP group, May 2026). VERIFIED.
2. GROUND IS ALREADY TILED FOR US. Protomaps daily planet: https://build.protomaps.com/YYYYMMDD.pmtiles (find the date at
   maps.protomaps.com/builds; BLAKE3 hashes given), ~120 GB for z0-15, "each additional zoom level roughly doubles the file size".
   The CLI cuts a sub-pyramid WITHOUT downloading the planet: `pmtiles extract <url> out.pmtiles --maxzoom=N [--bbox=W,S,E,N]`,
   `--dry-run` shows the size first. Example on record: a z0-5 world extract moved 17 MB. ODbL, credit "(c) OpenStreetMap
   contributors" (+ Protomaps). VERIFIED. Overture stays the alternative if a theme Protomaps lacks is needed (unlikely for this look).
3. AVIATION VECTORS, PER COUNTRY, FROM A BUCKET. openAIP exports live at
   https://storage.googleapis.com/29f98e10-a489-4c82-ae5e-489dbcd4912f/<cc>_<type>.<fmt> with type apt|asp|nav|obs|rpp|hot|hgl and
   fmt cup|geojson|json|mbtiles|nggeojson|xml (example on record: nz_apt.json). VERIFIED from the openAIP group. A Sep-2026 thread
   titled "Access Denied on Data Exports" was resolved; if the bucket refuses, the exports page https://www.openaip.net/data/exports
   (5,167 files) and Dale's key (vault: ESSCO/openaip-api.txt) are the route. UNCERTAIN whether the bucket needs the key today.
   Size reference: a whole-world openAIP vector PMTiles at zoom 9 was ~42 MB (community prototype, May 2026). VERIFIED (reported).
4. PRIOR ART TO EMULATE, NOT COPY (G354): Enroute Flight Navigation (Akaflieg Freiburg, open source) builds per-country aviation
   maps from openAIP + OFM + OSM; its public storage shows the scale (France aviation GeoJSON 4.3 MB, Germany 4.8 MB; mbtiles
   10-48 MB a country; terrain 8-40 MB a country). VERIFIED (storage listing). Their pipeline is the reference for the merge rules.
5. RENDERING THE PICTURES IS THE ONE HARD TOOLING QUESTION. The native MapLibre renderers for Python (mlnative, mapli, pymgl) run
   on LINUX ONLY ("Windows is not and will not be supported", pymgl; mlnative: Linux x86_64/aarch64). VERIFIED. TUF is Windows
   with no WSL (shop list: needs a restart). Options, in order:
   a. TRIAL (Phase 0): headless Chrome on TUF (proven in the shop for SVG->PNG) loading a MapLibre GL JS page with the three PMTiles
      and our style, screenshotting one tile per request. Slow, zero installs, Windows-native. Good for Europe at three zooms.
   b. WORLD CUT (Phase 3): either WSL on TUF (a restart + install: Dale's yes) running mlnative/mapli, or the Pi 5 itself (Linux
      aarch64, mlnative supports it) rendering overnight -- the Pi is the target device, so its own rendering is the truest proof.
      DECISION FOR DALE at the end of Phase 0, with the trial's timing numbers in hand.
6. SIZES (what we know; the rest is what P0.1 measures): Mapterhorn planet z0-12 = unknown until `pmtiles show` (first act);
   Protomaps world z0-8 LIKELY low hundreds of MB (z0-5 = 17 MB, doubling per zoom => z6 ~34, z7 ~70, z8 ~140 MB); aviation world
   LIKELY under 100 MB at z9. The drawn picture store is the big one: AvioVista's CONUS sectional store is 2.93 GB; a world at the
   same pixel density would be far larger, so the picture store is cut at LOWER zooms outside CONUS (reference only) -- the trial
   sets the zoom ceiling. UNCERTAIN until measured.

## 2. TOOLS ON TUF (check first; install only with Dale's yes)
- pmtiles CLI (go-pmtiles, single .exe from https://github.com/protomaps/go-pmtiles/releases): extract / show / verify / merge. NOT
  on TUF yet (UNCERTAIN). No admin needed; drop it in X:\essco\tools.
- tippecanoe 2.79.0 under Cygwin (shop list, VERIFIED on record): GeoJSON -> vector PMTiles for the aviation store.
- Python 3.10 on TUF with shapely 2.1.2 (on record); pyshp. For the merge: plain Python + shapely; no GDAL needed for vectors.
- rasterio: NOT needed if Mapterhorn is used (relief already tiled). Only the Copernicus fallback needs it.
- Headless Chrome (on record) for the trial renderer; MapLibre GL JS + pmtiles.js from a local copy (no CDN at run time).
- 7-Zip, git: on record. openAIP key: `. X:\essco\tools\esscocred.ps1; Get-EsscoCred -Name 'openaip-api.txt'` after TUF's vault is
  loaded (`& X:\essco\tools\esscocred.ps1 -Load`, Dale's passphrase) -- rules/credentials.md.

## 3. PHASE 0.1 -- SIZE IT (ENM-SIZE-MEASURE; closes when Dale has seen the table)
Each step is one quick check; no downloads beyond headers and dry runs. Output: D:\claude-scratch\ENM-SIZE-MEASURE\sizes.md.
A. Mapterhorn: `pmtiles show https://download.mapterhorn.com/planet.pmtiles` -> bytes, zoom range, tile count. Read
   https://download.mapterhorn.com/attribution.json and the GitHub LICENSE; write the credit line the data demands.
B. Protomaps: `pmtiles show https://build.protomaps.com/<date>.pmtiles`; then `pmtiles extract <url> x.pmtiles --maxzoom=6 --dry-run`,
   `--maxzoom=8 --dry-run`, `--maxzoom=10 --dry-run` -> three sizes. Europe bbox (-12,34,32,72) at --maxzoom=10 and 12 --dry-run.
C. openAIP: HEAD/size of <cc>_apt|asp|nav|obs.geojson for 10 countries spanning the continents (us, de, fr, br, za, au, jp, in, ca, mx)
   and for all of Europe; note the first-byte date of each. Note whether the bucket needs the key.
D. OpenFlightMaps: list its ~20 regions and the OFMX download route (login? format? size per region) -- the downloads page shows
   no files without a session; UNCERTAIN; record what the logged-in page offers.
E. OurAirports: https://davidmegginson.github.io/ourairports-data/airports.csv (+ runways.csv, navaids.csv, airport-frequencies.csv):
   sizes and dates (airports.csv was 12.7 MB on 2026-07-01, VERIFIED).
F. The table: source | zooms | bytes | date | credit line | licence note. One page. Dale reads it; P0.1 closes.

## 4. PHASE 0.2 -- THE EUROPE TRIAL (ENM-EUROPE-TRIAL; starts on Dale's yes; closes on his "that's the look")
Scratch: D:\claude-scratch\ENM-EUROPE-TRIAL. Europe bbox -12,34,32,72. Three zooms to show: 5 (continent), 8 (region), 11 (local).
B1. RELIEF: `pmtiles extract https://download.mapterhorn.com/planet.pmtiles relief-eu.pmtiles --bbox=-12,34,32,72 --maxzoom=11`.
    alt (only if Mapterhorn's licence fails the paid-app test): Copernicus GLO-30 1x1-degree COGs from s3://copernicus-dem-30m
    (eu-central-1, no account: `aws s3 ls --no-sign-request s3://copernicus-dem-30m/`; tile folders
    Copernicus_DSM_COG_10_N47_00_E008_00_DEM/), rasterio -> terrarium tiles -> PMTiles. Needs the rasterio install (Dale's yes).
B2. GROUND: `pmtiles extract https://build.protomaps.com/<date>.pmtiles ground-eu.pmtiles --bbox=-12,34,32,72 --maxzoom=11`.
B3. AVIATION: fetch openAIP apt/asp/nav/obs GeoJSON for every European cc (the list from step 3C/D); OFM for its countries where
    an export is reachable; OurAirports CSV filtered to Europe. Merge (section 5) -> aviation-eu.geojson -> tippecanoe ->
    aviation-eu.pmtiles (z4-11; airports and navaids as points with name/ident/type/elev; airspace polygons with class/floor/ceiling;
    obstacles as points with height).
B4. STYLE: one MapLibre style JSON, AvioVista's own look (G354: emulate, never copy): sectional-like relief tint + hillshade,
    water blue, class airspace lines in the sectional's colour logic (B solid blue, C magenta-ish, D dashed blue, E vignette) but
    AvioVista's type and weights; airport symbols by type; navaid compass roses off at low zoom. Reference pictures: Dale's nine
    SkyVector World VFR screenshots (ehud3 card EHUD3-WORLD-BASEMAP-OPENAIP, 2026-11-28).
B5. RENDER: headless Chrome + MapLibre GL JS page (local pmtiles:// sources) -> three PNGs at the three zooms over one spot
    (suggest Innsbruck / the Alps: relief, Class D/E, OFM-covered) and three over one openAIP-only spot (suggest Lisbon).
    Also render 4 tiles across a Germany/Austria border at z9 for the seam check (OFM-vs-openAIP ownership).
B6. THE LOOK: six pictures beside the SkyVector ones, in one page. Dale judges once. Timing noted (seconds per tile) -> feeds the
    renderer decision (section 1.5b).
Short tests per change (G007): B1-B3 each `pmtiles verify` + tile count; B3 counts per country before/after merge; B5 one tile
renders. No end-to-end run until Dale says "that's the look".

## 5. THE MERGE RULES (Phase 2 seed; written here so the trial uses them)
- One schema per feature class (ident, name, type, lat, lon, elev_ft, source, source_date, plus class-specific fields).
- Ownership by country: OFM wins inside its ~20 countries for airspace and airports; openAIP everywhere else; OurAirports fills
  airports absent from both (match on ICAO ident, then on name+distance < 1 km). Every feature carries `source` for the credit line.
- Duplicates: same ident within 2 km = one feature, the owner's geometry kept; log every merge decision to a counts file.
- Airways/intersections: only where a source has them (OFM in its countries); none invented (G000 draft 3).
- Dates: each source file's date carried into the tile metadata; shown on the layer (G003 (1), G004).

## 6. WHAT PHASE 3-5 INHERIT FROM THIS
- The three stores for the world are the same three extracts without --bbox, at the zoom ceilings P0 sets.
- The picture store: the trial's renderer timing decides WSL-on-TUF vs the Pi (Dale's call).
- Credit lines, generated from the source list at build (G003 (2)): "(c) OpenStreetMap contributors, Protomaps" · Mapterhorn /
  Copernicus line as its licence words it · "openAIP (CC BY-NC 4.0)" · "open flightmaps (OFMA GUL)" · "OurAirports".
- The seam check: `pmtiles verify` + a script that walks every zoom and asserts no missing tile inside the coverage polygon and
  compares the 1-px border of each neighbour pair (max colour delta) -- the automated edge-check of G005 (4).

## 7. OPEN QUESTIONS FOR DALE (asked in plain words when reached, one at a time)
1. Mapterhorn's tile licence, if it turns out unclear: use it (fast) or cut Copernicus ourselves (slow, certain)?
2. The renderer for the world cut: WSL on TUF (restart + install) or the Pi overnight?
3. The zoom ceiling outside CONUS for the picture store, once the trial shows sizes per zoom.
4. The openAIP written OK for a paid app (G003 (3)) -- who writes to them and when.

## SOURCES OPENED 2026-12-06 (for the record)
registry.opendata.aws/copernicus-dem; copernicus-dem-30m.s3.amazonaws.com/readme.html; docs.protomaps.com/pmtiles/cli,
/basemaps/downloads, /guide/getting-started; mapterhorn.com (home, data-access, attribution) + download.mapterhorn.com/attribution.json;
groups.google.com/g/openaip (bucket thread, World PMTiles thread May 2026); ourairports.com/data; cplx.vm.uni-freiburg.de enroute
storage listing; pypi.org mlnative / mapli / pymgl; 7-Zip switch docs (rules/credentials.md).
