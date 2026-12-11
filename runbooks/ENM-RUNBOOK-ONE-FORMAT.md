# ENM RUNBOOK -- ONE FORMAT FOR AVIOVISTA AND PILOTOOLS (written 2026-12-10 11:30; Dale 11:09: "write a ... runbook that creates
# the database, process maximizes execution and efficiency. Also plan for a update cycle.")  RUN 2026-12-10 (Dale GO 11:41):
# O1-O8 DONE on the Mac -- report X:\essco\_artifacts\enm\2026-12-10\out\one-format\REPORT.txt; nothing uploaded.
WHO: one Opus 5.5 Claude Code worker on the Mac (account mavspex), driver in a visible Terminal, the chat watches every 10 min.
Starts only after the G411 patent run ends (G411 WAITING) -- one big job per machine. Mac only (Dale 11:01: "keep it on MAC").
MECHANICS THAT ALREADY WORK -- reuse, never rewrite: runbooks/ENM-RUNBOOK-WORLD.md (S1-S8), Makefile, tools/bake.js, packs.py,
pack_tiles.py, check_world.py, make_style.py; tool versions tools.lock. Build folder BUILD=/Volumes/PROJECTS/claude-scratch/ENM-WORLD.

## WHAT (the finished set: TWO files, both PMTiles, read by AvioVista and by the Cloudflare Worker alike)
1. BASE PICTURES enm-base-YYYYMMDD.pmtiles: relief + ground drawn in the ENM look, 512 px WebP q85 (the size Austria measured),
   z0-11, NO text and NO aviation drawn in (names drawn live stay upright when AvioVista turns track-up). Built per zoom-5 pack
   (resumable), then joined into one world file. The app's packs are cut from it (`pmtiles extract --bbox`), same tiles, one look.
2. OVERLAY enm-overlay-YYYYMMDD.pmtiles: vector tiles, the world aviation store (airports, airspace, navaids, obstacles,
   reporting points) + the place names layer taken from ground-world (tile-join -l <places layer>; name read with pmtiles show).
   Small (aviation 0.3 GB today); rebuilt every AIRAC cycle without touching the pictures.
The 32 GB relief and 18 GB ground stores stay on the Mac as build material only; they are not shipped or served.

## ORDER (each step: its one short check; stop only at an unsafe or unclear step; one REPORT line per step)
O1 BAKE STYLE. make_style.py writes enm-style-bake.json = enm-style.json minus every symbol (text/icon) layer and every aviation
   layer. CHECK: gl-style-validate passes; layer count before -> after in the report.
O2 SPEED SHOT (~10 min, measured, not a test run). Bake the same 4 land packs with 1 baker, then with 4 bakers at once
   (packs.py gains --jobs N; 12 cores, 24 GB on the Mac). Keep the faster tiles-per-minute; write both numbers. 12-08 serial run:
   714 packs in ~9 h (packs.log, file times).
O3 BAKE. `caffeinate -i python3 tools/packs.py BUILD --style bake --jobs N --out base-packs/` z7-11, plus z0-6 into one file.
   Resumes on restart. CHECK per pack: pmtiles verify (as today). Progress line every 50 packs with % and a measured ETA.
O4 JOIN. `pmtiles merge` (go-pmtiles, tools.lock) of z0-6 + all packs -> enm-base-YYYYMMDD.pmtiles; if merge refuses that many
   inputs, tools/merge_packs.py (stdlib, reads each pack, writes one file through pack_tiles.py). CHECK: pmtiles verify; tile
   count = sum of the inputs; 10 world views (render-world.js, the S5 set) show no gap and no text.
O5 OVERLAY. While O3 bakes (light job): ENM-HOMOGENIZE LEFT items 1-3 (OpenFlightMaps in its 21 regions, the airport type and
   label priority findings, no duplicates), then build_aviation.py + tile-join of the places layer -> enm-overlay-YYYYMMDD.pmtiles
   (via mbtiles + `pmtiles convert` if tile-join will not write pmtiles). CHECK: pmtiles verify; counts beside 12-07's; largest
   tile under 500 KB; the S5 views again with the overlay on top: Haneda, Narita, Galeao, O'Hare, Anchorage, Cape Town named.
O6 PACKS FOR THE APP. `pmtiles extract enm-base.pmtiles enm-pack-5-X-Y.pmtiles --bbox=<square>` for every square with land; packs.json
   (square, bytes, sha256). CHECK: pmtiles verify each; byte total within 1 % of the base file's z7-11.
O7 WEB-SERVE PLAN UPDATED, NOTHING UPLOADED. runbooks/ENM-WEB-SERVE.md rewritten for the two files (raster `.webp` source + vector
   overlay; the R2 layout; the Protomaps Worker; CACHE_CONTROL immutable on dated names). Upload steps stay Dale's yes, one at a time.
O8 SAVE AND CLEAN. Deliverables (views, checks, counts, timing) to X:\essco\_artifacts\enm\<date>\out\one-format\. Old build pieces
   that the two files replace (pictures-world.pmtiles, packs/) are MOVED to BUILD/_old-<date>/ -- deleted only on Dale's word.
   Line "ONE FORMAT WAITING -- <sizes, times>".
DONE CHECK: two verified files; packs cut from the base; the 10 views pass; sizes and times measured; nothing uploaded.
UNDO: the old picture store and packs sit untouched in _old-<date>/ until Dale says delete; the repo change is one branch.

## UPDATE CYCLE (RULED G009, Dale 2026-12-10 11:22: "I approve the world map update cycle, with the overlay updated free every 28 days and the base pictures redrawn once a year")
- OVERLAY: every 28 days on the AIRAC date (next 2026-12-24, then 2027-01-21, 02-18 ...), same rhythm as AvioVista's FAA data.
  `make overlay` = fetch openAIP + OurAirports (nightly dump) + OFM, homogenize, build, check, dated name. Minutes to an hour.
  LICENCE: openAIP allows shipping in a paid app but NOT selling its data as a paid update -- the world overlay update must be free
  to every user, outside the paid US subscription (openaip.net licence statement, opened 2026-12-10).
- BASE PICTURES: once a year (relief and ground change slowly; ~one Mac day + a 38 GB upload), or sooner only when a look fix
  or a new source needs it. Dated names; the old set is deleted a week after the switch (peak = two sets).

## RULES THAT BIND THE RUN
Only what this page says; no new board lines (Dale adds those). No Fable. No outside service, upload, account or spend without
Dale's yes. No deletes (moves only). Facts from sources opened this run, VERIFIED / LIKELY / UNCERTAIN. A step that fails twice:
research, change method, one retry; then one FOR DALE line and carry on with the next step that does not depend on it.
