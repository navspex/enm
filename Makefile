# ENM -- one entry point for the world build (runbook ENM-RUNBOOK-WORLD section 7 item 1). Stages run in order, each writes
# its output; a re-run skips what is current (make compares file times). Build folder: BUILD (scratch, never in the repo).
#   make fetch     relief + ground extracts, openAIP + OurAirports       (long: ~15 min, 50 GB)
#   make aviation  the world aviation store
#   make style     build record (hashes, dates) + the dated style + the viewer pages into BUILD/web
#   make proof     the world pictures, the sheet and the no-gap check (S5)
#   make sizing    the S6 sizing bake (Austria z5-11) behind the size table
#   make pictures  the AvioVista built-in world map, z0-6 (Dale 2026-12-08: "built-in to zoom 6")
#   make packs     the AvioVista regional packs, z7-11, optional downloads (S6b; Dale 2026-12-08: "packs 7 to 11")
# Tool versions: tools.lock.

BUILD    ?= /Volumes/PROJECTS/claude-scratch/ENM-WORLD
RELIEF   ?= https://download.mapterhorn.com/planet.pmtiles
GROUND   ?= https://build.protomaps.com/20261206.pmtiles
TOOLS    := $(CURDIR)/tools
WEBFILES := map.html render-world.js render.js bake.js server.js package.json package-lock.json

.PHONY: fetch aviation style proof sizing pictures packs
fetch: $(BUILD)/relief.done $(BUILD)/ground.done $(BUILD)/aviation.done
aviation: $(BUILD)/aviation-world.pmtiles
style: $(BUILD)/web/enm-style.json $(addprefix $(BUILD)/web/,$(WEBFILES))
proof: $(BUILD)/shots/ENM-World-sheet.png
sizing: $(BUILD)/pictures-at.pmtiles
pictures: $(BUILD)/pictures-world.pmtiles

$(BUILD)/relief.done:
	mkdir -p $(BUILD)
	pmtiles extract $(RELIEF) $(BUILD)/relief-world.pmtiles --maxzoom=10 > $(BUILD)/relief.log 2>&1
	pmtiles verify $(BUILD)/relief-world.pmtiles && echo done > $@

$(BUILD)/ground.done:
	mkdir -p $(BUILD)
	pmtiles extract $(GROUND) $(BUILD)/ground-world.pmtiles --maxzoom=12 > $(BUILD)/ground.log 2>&1
	pmtiles verify $(BUILD)/ground-world.pmtiles && echo done > $@

# a file the export server resets is logged SKIPPED; re-fetch those countries gently: fetch_aviation.py DIR cc,cc 2
$(BUILD)/aviation.done:
	mkdir -p $(BUILD)
	python3 -I $(TOOLS)/fetch_aviation.py $(BUILD)/src > $(BUILD)/aviation.log 2>&1 && echo done > $@

$(BUILD)/aviation-world.pmtiles: $(BUILD)/aviation.done $(TOOLS)/build_aviation.py
	python3 -I $(TOOLS)/build_aviation.py $(BUILD)/src $@

$(BUILD)/build/manifest.json: $(BUILD)/relief.done $(BUILD)/ground.done $(BUILD)/aviation.done
	python3 -I $(TOOLS)/make_manifest.py $(BUILD) $(RELIEF) $(GROUND)

$(BUILD)/web/enm-style.json: $(BUILD)/build/manifest.json $(TOOLS)/render/enm-style.json $(TOOLS)/make_style.py
	mkdir -p $(BUILD)/web
	python3 -I $(TOOLS)/make_style.py $(BUILD) $@
	@test -x $(BUILD)/web/node_modules/.bin/gl-style-validate && $(BUILD)/web/node_modules/.bin/gl-style-validate $@ \
	  || echo "style not validated: run make proof once to install the render packages"

$(BUILD)/web/%: $(TOOLS)/render/%
	mkdir -p $(BUILD)/web
	cp $< $@

# npm ci only when node_modules is missing (a fresh BUILD; order-only below); it installs exactly package-lock.json
$(BUILD)/web/node_modules:
	cd $(BUILD)/web && npm ci

$(BUILD)/shots/ENM-World-sheet.png: $(BUILD)/web/enm-style.json $(addprefix $(BUILD)/web/,$(WEBFILES)) \
                                    $(BUILD)/aviation-world.pmtiles | $(BUILD)/web/node_modules
	mkdir -p $(BUILD)/shots
	cd $(BUILD) && node web/render-world.js 2>&1 | tee shots/render.log
	python3 -I $(TOOLS)/check_world.py $(BUILD)

# S6 sizing bake: Austria, z5-11, 512 px WebP; measured bytes and seconds per tile for the size table.
AT_BBOX := 9.4,46.3,17.3,49.1
$(BUILD)/pictures-at.pmtiles: $(BUILD)/web/enm-style.json $(addprefix $(BUILD)/web/,$(WEBFILES)) \
                              $(BUILD)/aviation-world.pmtiles | $(BUILD)/web/node_modules
	rm -rf $(BUILD)/pics-at
	cd $(BUILD) && node web/bake.js $(AT_BBOX) 5 11 pics-at
	python3 -I $(TOOLS)/pack_tiles.py $(BUILD)/pics-at $@ "ENM pictures Austria"
	rm -rf $(BUILD)/pics-at

# S6 built-in world map: the whole world z0-6 (Dale 2026-12-08). Tiles are baked into a folder, packed, then the folder goes.
WORLD_BBOX := -179.9999,-85.05,179.9999,85.05
$(BUILD)/pictures-world.pmtiles: $(BUILD)/web/enm-style.json $(addprefix $(BUILD)/web/,$(WEBFILES)) \
                                 $(BUILD)/aviation-world.pmtiles | $(BUILD)/web/node_modules
	cd $(BUILD) && node web/bake.js $(WORLD_BBOX) 0 6 pics-world
	python3 -I $(TOOLS)/pack_tiles.py $(BUILD)/pics-world $@ "ENM pictures world z0-6"
	pmtiles verify $@
	rm -rf $(BUILD)/pics-world

# S6b regional packs, z7-11, one per zoom-5 square with land or aviation (Dale 2026-12-08). Long: ~1 min a pack, ~700 packs.
# Re-running resumes: a pack already built is skipped. caffeinate keeps the Mac awake for the run.
packs: $(BUILD)/pictures-world.pmtiles
	caffeinate -i python3 $(TOOLS)/packs.py $(BUILD) 2>&1 | tee -a $(BUILD)/packs.log
