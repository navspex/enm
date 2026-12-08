# ENM-WEB-SERVE -- serving the ENM world map on the web (Cloudflare R2 + the Protomaps Worker)
Written 2026-12-08 for runbook ENM-RUNBOOK-WORLD step S7: PREPARE ONLY. Nothing here has been uploaded, deployed or set up.
Every step in section 5 is an outside-service step: it is Dale's to say yes to, one at a time (_shared.md ASK FIRST).
Facts are marked VERIFIED (source opened 2026-12-08), LIKELY or UNCERTAIN.

## 1. WHAT IS SERVED
The web map (runbook design A): MapLibre GL JS in the browser draws the three stores live with the one ENM style; nothing is
pre-rendered. AvioVista's picture packs are served alongside as plain whole-file downloads.

| Store / file (release-dated names, runbook 7.6)  | Bytes today (2026-12-08 build)  | Served as |
|---|---|---|
| enm-relief-YYYYMMDD.pmtiles (terrarium WebP, z0-10) | 32.3 GB | tiles through the Worker |
| enm-ground-YYYYMMDD.pmtiles (OSM vectors, z0-12)    | 18.0 GB | tiles through the Worker |
| enm-aviation-YYYYMMDD.pmtiles (z4-12)               | 0.3 GB  | tiles through the Worker |
| enm-style-YYYYMMDD.json + latest.json               | 15 KB   | plain files |
| fonts: Noto Sans Regular, Noto Sans Medium (glyph .pbf ranges) | ~a few MB | plain files |
| map page + maplibre-gl 5.24.1 + pmtiles 4.5.0 js/css | ~1.5 MB | plain files |
| AvioVista: enm-pictures-world (z0-6) + packs z7-11  | 0.09 GB + ~700 packs (S6b) | whole-file downloads |

## 2. R2 BUCKET LAYOUT (one bucket, e.g. `enm`)
```
enm/
  tiles/enm-relief-20261208.pmtiles
  tiles/enm-ground-20261208.pmtiles
  tiles/enm-aviation-20261208.pmtiles
  style/enm-style-20261208.json        <- tile URLs point at the dated TileJSONs below
  style/latest.json                    <- {"style": "enm-style-20261208.json"}; the only file cached short
  fonts/Noto Sans Regular/{range}.pbf
  fonts/Noto Sans Medium/{range}.pbf
  web/map.html  web/maplibre-gl.js  web/maplibre-gl.css  web/pmtiles.js
  aviovista/enm-pictures-world-20261208.pmtiles
  aviovista/packs/20261208/enm-pack-5-X-Y.pmtiles   (+ packs.json: square, area, bytes, sha256)
  SHA256SUMS
```
- Fonts: the style's glyphs now load from protomaps.github.io (an outside site). For the web serve they are copied into
  fonts/ and the style's "glyphs" points there, so the map depends on nothing outside our bucket. (VERIFIED the style uses
  only "Noto Sans Regular" and "Noto Sans Medium".)
- Release switch: a new build uploads new dated files beside the old ones, then latest.json is changed. The old set is
  deleted after a week. Peak storage is two sets, ~101 GB.

## 3. THE PROTOMAPS WORKER (tiles)
VERIFIED, docs.protomaps.com/deploy/cloudflare:
- Worker from the PMTiles repo, folder serverless/cloudflare (`npm install`, copy wrangler.toml.example to wrangler.toml,
  `npm run deploy`), or paste the bundled index.js in the dashboard.
- R2 bucket bound as the variable `BUCKET`.
- `PMTILES_PATH` = `tiles/{name}.pmtiles`.
- Tile URL `/NAME/{z}/{x}/{y}.<ext>`; TileJSON at `/NAME.json` (ext follows the store: .mvt for ground and aviation, .webp
  for relief).
- `PUBLIC_HOSTNAME` = the map's hostname, so the TileJSON gives absolute URLs.
- `CACHE_CONTROL`, default `public, max-age=86400`. We set `public, max-age=31536000, immutable`, because every store name
  carries its build date (runbook 7.6).
- "For the cache to work, the worker must be assigned a zone on your own domain, not workers.dev": a Custom Domain on a
  Pilotronics/ESSCO zone. "Purge Cache" clears the whole zone, so a dedicated hostname is recommended.
- Style sources become, e.g., `"ground": {"type": "vector", "url": "https://maps.<domain>/enm-ground-20261208.json"}`;
  relief stays `raster-dem` with `"encoding": "terrarium"`. make_style.py fills these instead of the local file names.

## 4. WHO MAY SEE IT
- CORS. VERIFIED: `ALLOWED_ORIGINS` is "a comma-separated list of allowed CORS origins. Default none."
  - Set to the ESSCO / Pilotronics origins only, e.g. `https://aviovista.com,https://aviovista.app,https://<essco site>,
    https://<pilotools site>`. Dale names the exact list.
  - Never `*`. The Protomaps quick-start uses `*`; we do not.
- Customer access: Cloudflare Access, the same product already used for jarvis.
  - VERIFIED (developers.cloudflare.com, self-hosted public app): an Access application on a public hostname in our zone is
    "deny by default"; a user must match an Allow policy. "Bypass does not enforce any Access security controls"; we never
    use Bypass on the map.
  - LIKELY: an Access application in front of a Worker's Custom Domain gates the Worker the same way. The opened page shows
    it for a Tunnel origin. Check during setup: no `CF_Authorization` cookie -> login page.
  - Design rule: the map page, its files and the tiles share ONE hostname (e.g. maps.<domain>, the Worker on `/` for tiles
    and the page files from R2 through the same Worker route, or Pages plus a path route). The browser then sends the Access
    login cookie with every tile request by itself.
  - UNCERTAIN: tiles on a second hostname behind Access would make each tile request a cross-site request without the
    cookie, and the map would fail. Keep one hostname.
  - Seat limit of the Zero Trust free plan: I don't know. It is not on the pages opened. Check Cloudflare's plans page
    before customers are added.
- Spending cap: VERIFIED, Workers pricing has "a Workers spending limit" that blocks new invocations at a set threshold.
  Set it.

## 5. MONTHLY COST AT OUR SIZE
VERIFIED prices, opened 2026-12-08:
- R2 (developers.cloudflare.com/r2/pricing):
  - Storage $0.015 / GB-month.
  - Class A $4.50 / million; Class B (reads) $0.36 / million.
  - Free each month: 10 GB storage, 1 M Class A, 10 M Class B.
  - Egress free.
- Workers Paid (developers.cloudflare.com/workers/platform/pricing): $5 / month with 10 M requests included, then
  $0.30 / million; no egress or bandwidth charge.
- docs.protomaps.com/deploy/cost: the calculator's example of 10 M tile requests, 110 GB stored and a 50% cache hit comes to
  "11.45 USD" per month, before free tiers.

Our size: 50.6 GB stored (101 GB during a release switch). R2 is read only on a cache miss (50% assumed, as in the Protomaps
example).

| Tile requests a month | Workers | R2 reads (misses) | R2 storage | Total |
|---|---|---|---|---|
| 1 M (light use)  | $5.00  | $0.00 (0.5 M, free)            | $0.61 | ~ $5.61 |
| 10 M             | $5.00  | $0.00 (5 M, free)              | $0.61 | ~ $5.61 |
| 50 M             | $17.00 | $5.40 (25 M - 10 M free)       | $0.61 | ~ $23 |

- A release-switch week (a second set held for 7 days) adds ~$0.18.
- Picture-pack downloads cost one Class B read each, with no egress charge.
- Uploads are ~1,000 Class A writes per release at 100 MB parts, so free.
- This meets the runbook target: tens of dollars a month, not hundreds.

## 6. OUTSIDE-SERVICE STEPS FOR DALE (not done; each needs his yes, one at a time)
1. Install the upload tool: VERIFIED, the dashboard upload stops at 300 MB, so the docs point to rclone; it is not on the Mac
   today. Alternatively, wrangler via npx (also not installed).
2. Create the R2 bucket `enm` (Cloudflare account, Standard storage).
3. Upload the dated stores, style, fonts, page files and SHA256SUMS. About 51 GB plus the AvioVista files.
4. Deploy the Protomaps Worker with `BUCKET`, `PMTILES_PATH`, `PUBLIC_HOSTNAME`, `ALLOWED_ORIGINS` and `CACHE_CONTROL` as
   in sections 3 and 4.
5. Add the Custom Domain (one hostname on a Pilotronics/ESSCO zone; Dale picks the name) and set the Workers spending limit.
6. Create the Access application on that hostname, with an Allow policy for the customer group.
7. Check (Claude can do these once the steps above are done):
   - `/enm-ground-YYYYMMDD.json` answers;
   - a tile shows `Cf-Cache-Status: HIT` on the second request;
   - a browser with no login is sent to the Access page.

## SOURCES OPENED 2026-12-08
docs.protomaps.com/deploy/cloudflare; docs.protomaps.com/deploy/cost; developers.cloudflare.com/r2/pricing;
developers.cloudflare.com/workers/platform/pricing; developers.cloudflare.com/cloudflare-one/policies/access;
developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/self-hosted-public-app.
