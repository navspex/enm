# ENM RUNBOOK -- THE WORLD MAP: ONE BUILD, EVERY SCREEN (Phases 1-3 on the Mac)
Written 2026-12-07 (Claude Desktop app, Mac) on Dale's order 20:48: "Research the best method for building a Global Navigation
Map for both the Aviovista Pi, Android, iOS, and windows rendering engines, and for serving on our website as a value added
service for our ESSCO and Pilotronics Customers. Then build the runbook tuned to the map blending process your research
discovers. We are aiming for lightweight combined with high resolution."
Rulings it obeys: enm G000-G007 (memory/goals/enm.md). Look approved: the Austria trial, Dale 2026-12-07 12:49 "AUSTRIA LOOKS GOOD
BUDDY". Machine: the Mac Mini (Dale 2026-12-06 16:57; G008 wording still waits on Dale). Machine facts: memory/reference/enm.md.
Every fact below was opened live 2026-12-07 and is marked VERIFIED / LIKELY / UNCERTAIN. Runbook ENM-RUNBOOK-P0 (Phase 0) is done.

## 0. THE FINISHED PRODUCT (what the research says we are building; every later section serves it)
ONE WORLD VFR REFERENCE MAP, ONE LOOK (the approved Austria style), DRAWN FOUR WAYS FROM ONE BUILD:
  - ESSCO / PILOTRONICS WEBSITE + PILOTOOLS: a scrollable world map in the browser, sharp at every zoom (vectors drawn live),
    relief to z10 (~76 m/pixel, softened above), ground detail to z12, aviation to z12; served as static files from Cloudflare R2,
    customer access controlled at the edge. Target running cost: tens of dollars a month, not hundreds (Protomaps cost page).
  - AVIOVISTA ON THE PI, WINDOWS, THE FIRE AND THE iPAD: the same look as picture tiles its own map code already draws; a light world
    base in the install (target well under 1 GB, measured in S6) and regional packs downloaded by the pilot (target a few hundred MB
    each, like the Austria cut). Works with no connection. Zoom ceilings (Dale 2026-12-08): built-in world z0-6; regional packs
    z7-11, optional downloads.
  - LATER, NATIVE LIVE: the same three stores read directly by MapLibre Native (pmtiles://file://), no rebuild.
  - EVERY COPY carries "REFERENCE ONLY - NOT FOR NAVIGATION", each source's data date and every credit line, generated from the
    source manifest at build time (G003); no source is ever sold by itself (openAIP's paid-app condition).
  "Lightweight" = small downloads, chosen by zoom ceilings and regional packs. "High resolution" = vectors drawn at the screen's own
  resolution plus a 30 m height grid drawn on the device; pictures only where AvioVista needs them, at 512 px for sharp screens.

## 1. WHAT THE RESEARCH FOUND
1. ONE STYLE, ONE FORMAT, EVERY ENGINE. The MapLibre family draws the same style JSON on the web (GL JS) and natively on Android,
   iOS, Linux and Windows (MapLibre Native). VERIFIED: maplibre.org/projects/native ("iOS, Android, macOS, Linux, and Windows
   under x86 or ARM"); platform table maplibre.org/maplibre-native/docs/book/platforms (Windows port exists, OpenGL only).
2. PMTILES READS EVERYWHERE, ONLINE AND OFF. MapLibre Android has read PMTiles since 11.7.0, both streamed (pmtiles://https://) and
   from device storage (pmtiles://file://), for vector, raster and raster-dem sources. VERIFIED:
   maplibre.org/maplibre-native/android/examples/data/PMTiles. iOS got PMTiles in 6.10.0 (VERIFIED, MapLibre newsletter Jan 2025).
   GL JS reads it with the pmtiles plugin (VERIFIED, trial). So one .pmtiles file serves the website and the offline device alike.
3. RELIEF IS DRAWN ON THE DEVICE, FROM ONE HEIGHT GRID. Hillshade (terrarium encoding included) is native on Android/iOS (VERIFIED:
   MapLibre Android HillshadeLayer docs). The color-relief (hypsometric tint) layer -- the one our approved look uses -- shipped in
   MapLibre Native (iOS 6.24.0 release notes "add Color-Relief Layer support (#3965)", and later per-frame fixes in Android 13.8.0 /
   iOS 7.1.0). VERIFIED (newreleases.io release notes). So the device carries heights, not pictures of hills: lighter and sharper.
4. A PICTURE STORE IS STILL RIGHT FOR AVIOVISTA TODAY. AvioVista's map on the Pi, Windows, the Fire and the iPad draws picture tiles
   with its own code ("Pi + iPad + Fire alike", memory/goals/ehud3.md G016-G018), and G005 settled "pictures for the Pi". The same
   style can be baked into picture tiles headlessly: Linux MapLibre Native "widely used in production for raster tile generation"
   (VERIFIED, platforms page); tools: mapgl-tile-renderer (MBTiles, webp, MIT; VERIFIED github README), Martin render (512 px tiles
   default; VERIFIED maplibre.org/martin), tileserver-gl. The trial renderer (headless Chrome + GL JS) already draws a view in ~1 s.
5. THE WEBSITE: STATIC FILES, NO TILE SERVER. Protomaps recommends Cloudflare R2 (no egress fees) with a small Worker that turns
   z/x/y into PMTiles range reads; their worked example is 11.45 USD/month for 10 M requests. VERIFIED: docs.protomaps.com/deploy,
   /deploy/cloudflare, /deploy/cost, /pmtiles/cloud-storage. ESSCO already runs Cloudflare (jarvis tunnel, rules/shop-capabilities).
6. LIGHTWEIGHT COMES FROM ZOOM CEILINGS AND REGIONAL PACKS, NOT FROM A NEW PLANET BUILD. Sizes VERIFIED by dry run 2026-12-07:
   relief z0-9 10 GB, z0-10 32 GB, z0-12 355.6 GB; ground z0-10 3.8 GB, z0-11 8.1 GB, z0-12 18 GB; Europe ground z0-12 5.8 GB;
   Austria relief z0-11 168 MB + ground z0-12 310 MB + aviation 1.2 MB. A custom Planetiler build can drop unused layers
   (--only-layers, VERIFIED weglide/planetiler-openmaptiles) but a planet build is 3 h on 16 CPU / 128 GB (VERIFIED OSM wiki
   Planetiler) -- G005 (1) "cut the world, don't build it" stands. A layer filter on the cut (tippecanoe tile-join) is tried only if
   measured savings are large (step 4).
7. HIGH RESOLUTION, WHERE IT MATTERS. Mapterhorn 512 px tiles: z10 ~76 m/pixel at the equator, z11 ~38 m, z12 ~19 m (arithmetic
   from 40,075 km / (2^z x 512)); Copernicus GLO-30 is 30 m, so z12 is native and z10 is a 2.5x overzoom that hillshade softens.
   LIKELY plan: world relief z0-10 for the web; z11-12 cut per region for the offline packs (mountain regions first).
8. LICENCE FOR PAID USE.
   - openAIP: CC BY-NC 4.0, but openaip.net states third parties may ship openAIP data with paid/commercial applications as long as
     they do not sell openAIP data by itself (e.g. as a paid monthly data update). VERIFIED (openaip.net Data License section).
     UNCERTAIN: a website map sold ONLY as a subscription -- ask openAIP in writing before charging for the web map alone (G003 (3)).
   - Protomaps / OSM: ODbL; credit "(c) OpenStreetMap contributors"; produced work offered on request (G003 (4)). On record.
   - Mapterhorn tiles: no tile licence statement found 2026-12-06 (UNCERTAIN); the data under it is Copernicus + national DEMs,
     mostly CC BY 4.0 / public domain, no non-commercial term seen (sizes.md). Resolve before sale (P0 open question 1).
   - OurAirports: public domain. VERIFIED (sizes.md 2026-12-06).
9. PRIOR ART (emulate, never copy): Enroute Flight Navigation ships offline per-country aviation vector maps from openAIP + open
   flightmaps, OFM winning where it is richer (VERIFIED, enroute manual Data Sources); Navigraph serves enroute charts as pre-rendered
   raster tiles for speed on older devices (VERIFIED, Navigraph docs). Our split -- vectors for web/native, pictures for AvioVista --
   matches both.

## 2. THE DESIGN (what this runbook builds)
ONE BUILD -> THREE SOURCE STORES + ONE STYLE -> FOUR OUTPUTS.
  Stores (all PMTiles): RELIEF (Mapterhorn terrarium WebP height grid) | GROUND (Protomaps OSM vectors) | AVIATION (openAIP +
  OurAirports vectors, one schema). Style: the approved Austria style, one JSON file, credits and dates generated into it.
  A. WEB (ESSCO / Pilotronics customers, Pilotools): MapLibre GL JS reads the three stores from R2 through the PMTiles Worker.
     World: relief z0-10, ground z0-12, aviation z4-12. Nothing pre-rendered. (Upload = Dale's yes; step 7 only prepares it.)
  B. AVIOVISTA (Pi, Windows, Fire, iPad -- its own map code): ONE PICTURE STORE (WebP raster PMTiles, the sectional's twin) baked
     from the same style: world base z0-6 in the app; regional packs z7-11, optional downloads (Dale 2026-12-08, after step 6
     measured bytes per tile).
  C. NATIVE LIVE (later, if an app moves to MapLibre Native): the same three stores as local pmtiles://file:// sources -- no new
     build needed. Recorded so nothing is built twice; nothing is done for C in this runbook.
  D. PROOF: the world picture set (every continent + one view across the date line) and the automated no-gap check.

## 3. WHERE IT STANDS (2026-12-07 20:45)
- Mac scratch: /Volumes/PROJECTS/claude-scratch/ENM-WORLD. Running in the background since 20:41 (started by the Desktop app):
  relief-world.pmtiles (Mapterhorn, z0-10, ~30 GB), ground-world.pmtiles (Protomaps 20261206, z0-12, ~17 GB), and the world openAIP +
  OurAirports fetch into src/ (restarted 20:51: a file that keeps dropping, e.g. cu_apt, is now logged as SKIPPED, not fatal). Each writes <name>.done when finished; logs *.log.
- Scripts in the enm repo on the Mac (/Volumes/PROJECTS/_github-only/enm, NOT COMMITTED):
  tools/fetch_aviation.py (world fetch, retries, rpp included), tools/build_aviation.py (the merge in the approved style's schema;
  checked on Austria 20:43, pmtiles verify passes), tools/render/* (Claude Code's Europe trial renderers).
- World viewer: ENM-WORLD/web/map.html (the approved Austria style; airspace drawn by class B/C/D/E so the US draws too) and
  ENM-WORLD/web/render-world.js (10 views + sheet). server.js serves the folder with Range support on 127.0.0.1:8765.

## 4. THE STEPS (each with its one short check, G007; stop only at an unsafe or unclear step)
S1 FINISH THE DOWNLOADS. Wait for relief.done, ground.done, aviation.done (check every few minutes; report start and each finish).
   If a .done is missing and its process is gone, re-run that one command (relief/ground: same pmtiles extract line from the logs;
   aviation: python3 -I tools/fetch_aviation.py src). aviation.done appears even if the fetch died: the run is good only if the
   log ends "<n> files; openAIP <m>". For each SKIPPED file, re-run once for that country (fetch_aviation.py src-retry cc) and copy
   it into src/openaip; a file still failing is listed for Dale, not chased. CHECK: `pmtiles verify` on both extracts;
   src/manifest.json lists every file with a date or an error; count of openAIP files.
S2 BUILD THE WORLD AVIATION STORE. `python3 -I /Volumes/PROJECTS/_github-only/enm/tools/build_aviation.py src aviation-world.pmtiles`.
   CHECK: pmtiles verify; aviation-world.counts.json written (countries, per-layer counts, OurAirports added); largest tile size
   reported (section 7, item 5).
S3 ONE STYLE FILE, THE MAKEFILE, THE MANIFEST (section 7, items 1-4). Move the style out of web/map.html into tools/render/enm-style.json (sources as {RELIEF}/{GROUND}/{AVIATION}
   placeholders, credits + source dates generated from manifest.json and the extracts' metadata, "REFERENCE ONLY" kept). map.html and
   every renderer read that one file. Write the Makefile, tools.lock and build/manifest.json (SHA-256 of every input). Installing
   @maplibre/maplibre-gl-style-spec into the render folder is a local install: ask Dale first, then run gl-style-validate.
   CHECK: gl-style-validate clean; the Austria close-up renders identical to the approved picture (side by side, by eye).
S4 GROUND LAYER TRIM -- MEASURE, THEN DECIDE. List the ground layers the style actually draws (earth, water, landuse, roads,
   boundaries, places). Try `tile-join` (tippecanoe 2.79 on the Mac) keeping only those layers on the Austria cut; compare bytes.
   Keep the trim for the world only if it saves more than 25 %; otherwise skip it. CHECK: the numbers, in one line.
S5 WORLD PROOF. `node web/render-world.js` (serves ENM-WORLD on :8765; writes shots/*.png and shots/ENM-World-sheet.png). Look at every
   picture yourself before Dale does: no blank tiles, labels present, credits bar present, the date-line view continuous.
   NO-GAP CHECK (G005 (4)): `pmtiles show` each store -> tile counts and zoom range; relief and ground were cut with no bbox, so the
   counts must equal the planet's at those zooms; aviation must cover z4-12. Write shots/checks.txt.
   Open the sheet and the ten views for Dale (`open -a Preview ...`), per PLAIN ANSWERS ("the picture for a look Dale must judge is
   opened for him").
S6 THE PICTURE STORE -- SIZE IT ON AUSTRIA FIRST. Bake Austria (bbox 9.4,46.3,17.3,49.1) from the same style into WebP raster tiles,
   512 px, z5-11, as one PMTiles. Use the trial page in headless Chrome (puppeteer-core is installed in web/node_modules) one tile per
   view, or mapgl-tile-renderer if it installs cleanly (npm into the scratch folder = a local install; ask Dale first). CHECK: average
   bytes per tile per zoom and seconds per tile. Then write a table: world land tiles per zoom x bytes per tile = GB, and hours to bake
   on the Mac. STOP AND ASK DALE, one question: the zoom ceiling of the world base (z8 suggested) and of the regional packs (z11
   suggested). The world bake runs only after his answer.
   RULING (Dale 2026-12-08): "Built-in world map to zoom 6." ... "updated decision: yes, built-in to zoom 6, packs 7 to 11".
   BUILT-IN WORLD: `make pictures` bakes the whole world z0-6 into one PMTiles and runs `pmtiles verify` on it.
S6b THE REGIONAL PACKS -- REQUIRED (Dale 2026-12-08: "Building the regional packs is a required step of the runbook: add it to
   the runbook and build them."). Bake z7-11 from the same style with the same baker, region by region into one shared tile
   folder (a tile two regions share is drawn once; a stopped bake resumes where it stopped), pack each region into its own
   PMTiles (`make packs`), `pmtiles verify` each, and write shots/packs-table.txt: region, tiles, MB, minutes to bake.
   The packs are optional downloads in AvioVista; nothing is uploaded here. Long step: start line with its length, check-ins at
   milestones (rules/long-operations.md). The tile folder is deleted once every pack verifies (rule 22).
   PACK SHAPE: one pack per zoom-5 map square (11.25 degrees of longitude, ~1,000 km across at mid latitudes), 5,456 tiles
   each, no overlap, edge to edge with the built-in map; open-sea squares get none (tools/packs.py).
   RESULT 2026-12-08: built-in world z0-6 = 90 MB (verified). 714 packs, all `pmtiles verify` clean, 38 GB in all,
   largest 327 MB (south China, N22-32 E101-112), Chicago-Great Lakes 147 MB; baked in 9.3 h on the Mac.
   Tiles are cut from the map's own canvas, not a screen grab (a screen grab gave 1 blank tile in ~350 in the 2026-12-08 test).
S7 PREPARE THE WEB SERVE (no upload). Write runbooks/ENM-WEB-SERVE.md: R2 bucket layout (relief/ground/aviation/style/fonts),
   the Protomaps Cloudflare Worker, CORS limited to the ESSCO/Pilotronics origins, customer access through Cloudflare Access (already
   in use for jarvis), monthly cost from docs.protomaps.com/deploy/cost at our size. Uploading, Worker deploy and any account step
   are outside services: list them for Dale; do not do them.
S8 SAVE AND CLEAN. Deliverables (sheet, views, checks.txt, counts, size table) to X:\essco\_artifacts\enm\<YYYY-MM-DD>\out\ (that is
   ~/mnt_x/essco/_artifacts/enm/ on the Mac). Commit the scripts, the style and this runbook to the enm repo on the Mac with a clear
   message; PUSH TO GITHUB ONLY ON DALE'S YES (navspex/enm is public). Delete the backup
   ENM-WORLD/build_aviation.cc-2026-12-07.py.bak once the commit holds the new merge. Leave the big stores in place (they are the
   build). Then tell Dale it is ready for /mcpu enm. Stop.

## 5. STOPS FOR DALE (ask one at a time, plain words)
1. S6: the zoom ceilings of the AvioVista picture store (world base, regional packs), with the measured table in front of him.
   ANSWERED 2026-12-08: built-in z0-6; packs z7-11, optional downloads; building the packs is required (S6b).
2. Any install beyond what is on the Mac (mapgl-tile-renderer, GDAL, rasterio): ask first.
3. Push to GitHub; any Cloudflare upload or deploy; any message to openAIP or Mapterhorn: ask first.
4. Licence before sale (not tonight's work, listed only): Mapterhorn tile licence; openAIP written OK for a web-only subscription.

## 6. RULES THAT BIND THE RUN
Rulebook first: read ~/mnt_x/essco/essco-claude-memory/memory/_shared.md from disk (the CLAUDE.md @X:/ import does not resolve on
the Mac). Rule 21: this runbook's steps and nothing else. G007: one short check per change, no repeat tests. Rule 20: two failed
fixes -> start clean; research before any fix. Rule 22: every scratch file the run makes is removed or saved before it ends.
Never print a credential. Facts to Dale marked VERIFIED / LIKELY / UNCERTAIN; say WRITTEN / WIRED / RUNNING.

## 7. BUILD PRACTICES (researched 2026-12-07; the steps above follow them)
1. ONE ENTRY POINT, STAGED AND RE-RUNNABLE. A Makefile in the enm repo: targets fetch -> aviation -> style -> proof -> pictures,
   each writing its output and a .done stamp; a re-run skips what is current. (Pattern: a single top Makefile orchestrating
   verified stages, arxiv 2006.03018.) Created in S3 from the commands that already worked; no new logic.
2. INPUTS ARE VOLATILE: RECORD AND HASH THEM. Every downloaded input gets URL, source date, bytes and SHA-256 in
   build/manifest.json (reproducible-builds.org "Volatile inputs can disappear": ensure integrity with cryptographic checksums).
   The credit lines and dates on the map are generated from this manifest (G003), so provenance and display cannot drift apart.
3. PIN THE TOOLS. Versions recorded in tools.lock (pmtiles, tippecanoe 2.79.0, node, maplibre-gl 5.24.1, puppeteer-core, Chrome);
   package-lock.json committed for the render folder. (Hermetic inputs with fully resolved versions: GitLab reproducible-builds
   handbook.)
4. VALIDATE THE STYLE ON EVERY CHANGE. `gl-style-validate enm-style.json` from @maplibre/maplibre-gl-style-spec (the same spec
   MapLibre GL JS and MapLibre Native use; VERIFIED github maplibre-style-spec README). One short check per change (G007).
5. TILE BUILD RULES FOR AVIATION. Safety-relevant points (airports, navaids, obstacles, reporting points) are never thinned by
   density: -r1 and per-feature minzoom instead of --drop-densest-as-needed (tippecanoe docs: -r1 stops automatic point dropping;
   default limits are 500 KB and 200,000 features per tile). Report the largest tile after each build; if any tile passes 500 KB,
   raise the feature's minzoom, not drop features.
6. RELEASES ARE IMMUTABLE AND VERSIONED. Output names carry the build date: enm-relief-YYYYMMDD.pmtiles, enm-ground-..., enm-aviation-...,
   enm-style-YYYYMMDD.json, plus SHA256SUMS. On the web they are cached for a year as immutable; one small latest.json names the
   current set and is never cached long (CDN practice: content-versioned files immutable, entry point revalidated; Cloudflare docs
   recommend content-versioned names across releases).
7. THE CODE'S OWN RECORD (rule 19). Every function in tools/ carries its note; logic lives in the repo, never only in scratch.
8. ONE BIG CHECK AT THE PHASE END (G007). The world proof pictures and the no-gap check (S5) are the phase's test; they run once.

## SOURCES OPENED 2026-12-07
maplibre.org/projects/native; maplibre.org/maplibre-native/docs/book/platforms; maplibre.org/maplibre-native/android/examples/data/PMTiles;
github.com/maplibre/maplibre-style-spec (gl-style-validate); github.com/mapbox/tippecanoe + felt/tippecanoe docs (limits,
-r1, drop strategies); reproducible-builds.org/docs/volatile-inputs; handbook.gitlab.com reproducible-builds;
arxiv.org/pdf/2006.03018 (Makefile-orchestrated verified builds); developers.cloudflare.com workers version-skew;
maplibre.org/news/2025-02-03-maplibre-newsletter-january-2025; maplibre.org/maplibre-native/android/api (HillshadeLayer);
newreleases.io maplibre-native ios-v6.24.0, ios-v7.1.0, android-v13.8.0; maplibre.org/news/2026-03-03 (hillshade algorithms merged);
maplibre.org/martin/sources-styles/rendering; github.com/ConservationMetrics/mapgl-tile-renderer; github.com/maptiler/tileserver-gl;
docs.protomaps.com/deploy, /deploy/cloudflare, /deploy/cost, /pmtiles/cloud-storage, /basemaps/build; protomaps.com/faq;
openaip.net (Data License); groups.google.com/g/openaip/c/mUdnOppU5Eo; github.com/weglide/planetiler-openmaptiles;
wiki.openstreetmap.org/wiki/Planetiler; akaflieg-freiburg.github.io/enrouteManual (Data Sources, Custom Vector Maps);
developers.navigraph.com/docs/charts/enroute-charts; plus the 2026-12-07 dry runs on the Mac (pmtiles extract --dry-run).
