# Description: Build targets for the AES vehicle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
PY ?= python3
TOOLS ?= $(HOME)/fpga-tools
CVC ?= cvc64
DATA := results/traces_aes_windowed_100k.csv
DATA2 := results/traces_aes_windowed_100k_v2.csv

.PHONY: all analyze tvla build help
help:
	@echo "AES calibration (known key). Targets:"
	@echo "  make analyze   per-byte L1/L2/L3 CPA rank-1 + TVLA + MI on committed traces"
	@echo "  make tvla      1000-perm null TVLA + L3-independence on committed traces"
	@echo "  make build     compile the CVC gate-level sim (needs cvc64) as a smoke test"
	@echo "  make all       analyze + tvla"
analyze:
	$(PY) sca/analyze3.py $(DATA)
	@[ -f $(DATA2) ] && $(PY) sca/analyze3.py $(DATA2) || true
tvla:
	$(PY) sca/tvla_v2.py $(DATA) 1000
build:
	cd . && $(CVC) rtl/tb_single.sv work/aes_xil.v work/cvc_cells.v && mv -f cvcsim work/cvcsim_aes_zd
all: analyze tvla
