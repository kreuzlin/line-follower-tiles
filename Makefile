# Build pipeline:  make            export + check + 3mf into out/
#                  make publish    same, then copy to tiles/ (only if the check passes)
#                  make inlay      inlay variant into out/inlay (not published)
PYTHON  ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3)
OUT     ?= out

.PHONY: all export check 3mf publish inlay clean venv

all: check 3mf

export:
	scripts/export.sh -o $(OUT)

check: export
	$(PYTHON) scripts/check_tiles.py --out $(OUT)

3mf: export
	$(PYTHON) scripts/make_3mf.py --out $(OUT)

# Copy the print files to tiles/ - prerequisites make sure the check passed first.
publish: check 3mf
	rm -rf tiles && mkdir -p tiles
	cp $(OUT)/overview.png tiles/
	for d in $(OUT)/*/; do n=$$(basename $$d); [ -f $$d/$${n}_base.stl ] || continue; \
	  mkdir -p tiles/$$n; cp $$d/$${n}_base.stl $$d/$${n}_line.stl $$d/$$n.3mf $$d/$$n.png tiles/$$n/; done
	@echo "tiles/ updated"

inlay:
	scripts/export.sh -o $(OUT)/inlay -m inlay
	$(PYTHON) scripts/check_tiles.py --out $(OUT)/inlay --mode inlay

venv:
	python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

clean:
	rm -rf $(OUT)
