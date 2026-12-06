# Build pipeline:  make            export + check + 3mf into out/
#                  make publish    same, then copy to tiles/ (only if the check passes)
#                  make raised     variant: line fully on top (0 inlaid / 2 raised) into out/raised
#                  make inlay      variant: line flush (2 inlaid / 0 raised) into out/inlay
#                  (variants are checked, not published; the 3MF settings are made for the default)
PYTHON  ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
OUT     ?= out

.PHONY: all export check 3mf check3mf publish raised inlay clean venv profile profile-kobra-s1

all: check check3mf

export:
	scripts/export.sh -o $(OUT)

check: export
	$(PYTHON) scripts/check_tiles.py --out $(OUT)

3mf: export
	$(PYTHON) scripts/make_3mf.py --out $(OUT)

check3mf: 3mf
	$(PYTHON) scripts/check_3mf.py --dir $(OUT)

# Rebuild the embedded Bambu Studio project settings (macOS, Bambu Studio installed)
profile:
	$(PYTHON) scripts/make_print_profile.py

# Rebuild the embedded Kobra S1 settings from a checkout of ANYCUBIC-3D/AnycubicSlicerNext
# (see scripts/make_kobra_s1_profile.py): make profile-kobra-s1 ASN=/path/to/checkout
profile-kobra-s1:
	$(PYTHON) scripts/make_kobra_s1_profile.py $(ASN)/resources/profiles/Anycubic

# Copy the print files to tiles/ - prerequisites make sure the checks passed first.
publish: check check3mf
	rm -rf tiles && mkdir -p tiles
	cp $(OUT)/overview.png tiles/
	for d in $(OUT)/*/; do n=$$(basename $$d); [ -f $$d/$${n}_base.stl ] || continue; \
	  mkdir -p tiles/$$n; cp $$d/$${n}_base.stl $$d/$${n}_line.stl $$d/$${n}_*.3mf $$d/$$n.png tiles/$$n/; done
	mkdir -p tiles/edge; cp $(OUT)/edge/edge.stl $(OUT)/edge/edge_x2.stl $(OUT)/edge/edge_*.3mf $(OUT)/edge/edge.png tiles/edge/
	mkdir -p tiles/blank; cp $(OUT)/blank/blank.stl $(OUT)/blank/blank_*.3mf $(OUT)/blank/blank.png tiles/blank/
	mkdir -p tiles/edge_corner; cp $(OUT)/edge_corner/edge_corner.stl $(OUT)/edge_corner/edge_corner_x4.stl $(OUT)/edge_corner/edge_corner_*.3mf $(OUT)/edge_corner/edge_corner.png tiles/edge_corner/
	@echo "tiles/ updated"

raised:
	OPENSCAD_ARGS="-D line_inlay_layers=0 -D line_raised_layers=2" scripts/export.sh -o $(OUT)/raised
	$(PYTHON) scripts/check_tiles.py --out $(OUT)/raised --inlay-layers 0 --raised-layers 2

inlay:
	OPENSCAD_ARGS="-D line_inlay_layers=2 -D line_raised_layers=0" scripts/export.sh -o $(OUT)/inlay
	$(PYTHON) scripts/check_tiles.py --out $(OUT)/inlay --inlay-layers 2 --raised-layers 0

venv:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

clean:
	rm -rf $(OUT)
