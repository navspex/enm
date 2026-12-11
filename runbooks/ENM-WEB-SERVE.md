# ENM-WEB-SERVE -- serving the ENM world map on the web (Cloudflare R2 + the Protomaps Worker): THE TWO FILES
Rewritten 2026-12-10 for runbook ENM-RUNBOOK-ONE-FORMAT step O7 (replaces the 2026-12-08 three-store plan: relief + ground +
aviation drawn live). PREPARE ONLY: nothing here has been uploaded, deployed or set up. Every step in section 6 is an
outside-service step: it is Dale's to say yes to, one at a time (_shared.md ASK FIRST).
Facts are marked VERIFIED (source opened 2026-12-10), LIKELY or UNCERTAIN.

## 1. WHAT IS SERVED -- the same two files AvioVista reads
The web map draws the base pictures as a raster layer and the overlay on top with the ENM style's text and aviation layers
(tools/render/map.html `?base=...&overlay=...` is the working model). The 32 GB relief and 18 GB ground stores stay on the Mac
as build material: they are not uploaded.

| File (dated names, runbook 7.6) | Bytes (2026-12-10 build) | Served as |
|---|---|---|
| tiles/enm-base-YYYYMMDD.pmtiles -- 512 px WebP q85 pictures, z0-11, no text, no aviation | 36.0 GB | `/enm-base-YYYYMMDD/{z}/{x}/{y}.webp` through the Worker |
| tiles/enm-overlay-YYYYMMDD.pmtiles -- vector: airports, airspace, navaids, obstacles, reporting points, place names, z0-12 | 1.29 GB | `/enm-overlay-YYYYMMDD/{z}/{x}/{y}.mvt` through the Worker |
| style/enm-style-YYYYMMDD.json + style/latest.json | ~15 KB | plain files |
| fonts: Noto Sans Regular, Noto Sans Medium (glyph .pbf ranges) | a few MB | plain files |
| web: map page + maplibre-gl 5.24.1 + pmtiles 4.5.0 js/css | ~1.5 MB | plain files |
| aviovista/packs/YYYYMMDD/enm-pack-5-X-Y.pmtiles + packs.json -- cut from the base file (O6) | 35.9 GB (714 packs) | whole-file downloads |

- VERIFIED (github.com/protomaps/PMTiles serverless/cloudflare/src/index.ts, read 2026-12-10): the Worker maps the request's
  extension to the archive's tile type -- `mvt`, `png`, `jpg`, `webp`, `avif` -- and answers 400 when they differ, so the base
  is asked for as `.webp` and the overlay as `.mvt`.
- The style the web page loads is the ENM style with two sources: `base` (raster, `"tileSize": 512`, url the base TileJSON)
  and `ov` (vector, url the overlay TileJSON); the text and aviation layers read `ov`. make_style.py fills the dated TileJSON
  URLs instead of the local file names.
- The overlay changes every 28 days (AIRAC); the base once a year (UPDATE CYCLE, G009). Neither upload touches the other.

## 2. R2 BUCKET LAYOUT (one bucket, e.g. `enm`)
```
enm/
  tiles/enm-base-20261210.pmtiles
  tiles/enm-overlay-20261210.pmtiles
  style/enm-style-20261210.json        <- tile URLs point at the dated TileJSONs
  style/latest.json                    <- {"style": "enm-style-20261210.json"}; the only file cached short
  fonts/Noto Sans Regular/{range}.pbf
  fonts/Noto Sans Medium/{range}.pbf
  web/map.html  web/maplibre-gl.js  web/maplibre-gl.css  web/pmtiles.js
  aviovista/packs/20261210/enm-pack-5-X-Y.pmtiles   (+ packs.json: square, bytes, sha256)
  SHA256SUMS
```
- Fonts: the style's glyphs load from protomaps.github.io today; for the web serve they are copied into fonts/ and "glyphs"
  points there, so the map depends on nothing outside our bucket. The style uses only "Noto Sans Regular" and "Noto Sans Medium".
- AvioVista's built-in world map is the base file's zoom 0-6 (`pmtiles extract --maxzoom=6`), shipped inside the app, not
  served.
- Release switch: new dated files go up beside the old, then latest.json changes. An overlay switch adds 1.29 GB; a base
  switch adds 36.0 GB. The old set is deleted a week after its switch (peak = two sets, G009).

## 3. THE PROTOMAPS WORKER (tiles)
VERIFIED, docs.protomaps.com/deploy/cloudflare (read 2026-12-10):
- Deploy: dashboard (Create Worker, paste the bundled index.js from pmtiles.io/index.js) or wrangler from the PMTiles repo,
  folder serverless/cloudflare (`npm install`, copy wrangler.toml.example to wrangler.toml, set the bucket name,
  `npm run deploy`).
- `BUCKET`: an R2 binding (Bindings > Add > R2 bucket), not a variable.
- `PMTILES_PATH` = `tiles/{name}.pmtiles` (default `{name}.pmtiles`).
- `PUBLIC_HOSTNAME` = the map's hostname, so the TileJSON gives absolute URLs.
- `ALLOWED_ORIGINS`: "a comma-separated list of allowed CORS origins. Default none." We list our origins only, never `*`.
- `CACHE_CONTROL`: default `public, max-age=86400` (1 day). We set `public, max-age=31536000, immutable`: every file name
  carries its build date, so a cached tile can never go stale; a new build is a new name.
- Tile URL `/NAME/{z}/{x}/{y}.<ext>`, TileJSON `/NAME.json`.
- "For the cache to work, the worker must be assigned a zone on your own domain, not `workers.dev`": a Custom Domain on a
  Pilotronics/ESSCO zone. Cache invalidation clears the whole zone, so a dedicated hostname is recommended.
- The page warns R2 answers slower (500 ms or more) than other storage: the edge cache (above) is what makes repeat tiles fast.

## 4. WHO MAY SEE IT
Unchanged from the 2026-12-08 plan (sources opened that day; not re-opened in this step):
- CORS: `ALLOWED_ORIGINS` = the ESSCO / Pilotronics origins only (aviovista.com, aviovista.app, the ESSCO and Pilotools
  sites); Dale names the exact list.
- Customer access: Cloudflare Access on the map's one hostname ("deny by default"; never Bypass). LIKELY it gates a Worker's
  Custom Domain the same way; check at setup (no `CF_Authorization` cookie -> login page). Page, files and tiles on ONE
  hostname so the login cookie goes with every tile request. Zero Trust free-plan seat limit: I don't know.
- Workers spending limit: set it.

## 5. MONTHLY COST AT OUR SIZE
VERIFIED, developers.cloudflare.com/r2/pricing (read 2026-12-10, page dated 2026-12-08):
- Storage (Standard) $0.0185 / GB-month -- a scheduled rise from $0.015; pay-as-you-go subscriptions started before
  2027-01-01 keep $0.015 until 2027-03-15.
- Class A $4.50 / million; Class B (reads) $0.36 / million. Free each month: 10 GB storage, 1 M Class A, 10 M Class B.
- Egress: "There are no charges for egress for any storage class."
- Workers Paid: $5 / month with 10 M requests included, then $0.30 / million (2026-12-08 plan; not re-opened).

Stored: base 36.0 GB + overlay 1.29 GB + packs 35.9 GB (714 packs) = 73.2 GB (the packs repeat the base's z7-11 bytes).
| Tile requests a month | Workers | R2 reads (misses, 50%) | R2 storage (63 GB over the free 10) | Total |
|---|---|---|---|---|
| 1 M (light use) | $5.00  | $0.00 (0.5 M, free)       | $1.17 | ~ $6.17 |
| 10 M            | $5.00  | $0.00 (5 M, free)         | $1.17 | ~ $6.17 |
| 50 M            | $17.00 | $5.40 (25 M - 10 M free)  | $1.17 | ~ $23.57 |

- Storage at the old $0.015 (an account opened before 2027-01-01, until 2027-03-15): $0.95 instead of $1.17.
- A base switch week (a second 36 GB held 7 days) adds ~$0.16; an overlay switch (1.3 GB) under a cent.
- A pack download is one Class B read; no egress charge. Uploads are ~1,500 Class A writes at 100 MB parts: free.
- Against the 2026-12-08 plan (50.6 GB stored live-drawn stores): the two files are 37.3 GB; with the packs 73.2 GB. Still
  tens of dollars a month at most, not hundreds.

## 6. OUTSIDE-SERVICE STEPS FOR DALE (not done; each needs his yes, one at a time)
1. Install the upload tool: the dashboard upload stops at 300 MB (2026-12-08 plan), so rclone or wrangler via npx; neither
   is on the Mac today.
2. Create the R2 bucket `enm` (Cloudflare account, Standard storage).
3. Upload the two dated files, style, fonts, page files, the packs and SHA256SUMS (~73 GB).
4. Deploy the Protomaps Worker with `BUCKET`, `PMTILES_PATH`, `PUBLIC_HOSTNAME`, `ALLOWED_ORIGINS` and `CACHE_CONTROL` as in
   section 3.
5. Add the Custom Domain (one hostname on a Pilotronics/ESSCO zone; Dale picks the name) and set the Workers spending limit.
6. Create the Access application on that hostname, with an Allow policy for the customer group.
7. Checks Claude can run once 1-6 are done: `/enm-base-YYYYMMDD.json` and `/enm-overlay-YYYYMMDD.json` answer; a `.webp` and
   an `.mvt` tile show `Cf-Cache-Status: HIT` on the second request; a browser with no login is sent to the Access page.

## SOURCES OPENED 2026-12-10
docs.protomaps.com/deploy/cloudflare; developers.cloudflare.com/r2/pricing;
github.com/protomaps/PMTiles serverless/cloudflare/src/index.ts (extension-to-tile-type table).
Carried from 2026-12-08 (not re-opened): developers.cloudflare.com/workers/platform/pricing; Cloudflare Access pages.
