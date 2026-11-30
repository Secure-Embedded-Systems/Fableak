#!/usr/bin/env bash
# Description: Run fasm2bels to rebuild the physical netlist
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
set -eo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/../build"

REPO=/media/dillibabu/PortableSSD/backup_folders/Desktop/Experiments/f4pga-xc-fasm2bels-master
PY=/home/dillibabu/miniconda3/envs/f4pga_xc_fasm2bels/bin/python
DB=/media/dillibabu/PortableSSD/code/faultanalysis/croc_cvxif_mlkem_25Apr/phase22_captureE2_re_backtrack/results/M_BT0_fasm_2026-05-19/fasm2bels/xc7a35tftg256-2_channels.db
DBROOT=/media/dillibabu/PortableSSD/tools/PQC/tools/nextpnr-xilinx/xilinx/external/prjxray-db/artix7
PART=xc7a35tftg256-2

cd "$REPO"
PYTHONPATH="$REPO" "$PY" -m fasm2bels \
    --connection_database "$DB" \
    --db_root "$DBROOT" \
    --part "$PART" \
    --allow_orphan_sinks \
    --fasm_file  "$OUT/prince_cw305.fasm" \
    --top        cw305_top \
    --verilog_file "$OUT/prince_cw305_phys.v" \
    --xdc_file     "$OUT/prince_cw305_phys.xdc" \
    2> "$OUT/5_fasm2bels.log"

echo "exit=$?"
ls -la "$OUT/prince_cw305_phys.v" "$OUT/prince_cw305_phys.xdc" 2>/dev/null
echo "--- cell census ---"
grep -oE "^ *(LUT6_2|LUT[1-6]|FDRE|FDSE|CARRY4|IBUF|OBUF|IOBUF|BUFG|BUFGCTRL|ODDR)" \
     "$OUT/prince_cw305_phys.v" 2>/dev/null | sort | uniq -c | sort -rn | head -15
