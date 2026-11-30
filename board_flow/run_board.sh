#!/usr/bin/env bash
# Description: open flow to a board-loadable CW305 AES bitstream, yosys, nextpnr-xilinx, prjxray
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
set -eo pipefail
NPX=${NPX:-$HOME/tools/nextpnr-xilinx}; XRAY=${XRAY:-$HOME/prjxray}; YOSYS=${FABLEAK_YOSYS:-yosys}   # yosys 0.50+56
DB=$NPX/xilinx/external/prjxray-db/artix7; PART=xc7a35tftg256-2
cd "$(dirname "$0")"
$YOSYS -q -l work/1_yosys.log synth_board.ys
$NPX/build/nextpnr-xilinx --chipdb $NPX/xilinx/$PART.bin --xdc cw305_board.xdc --json work/cw305_top.json \
  --router router1 --write work/cw305_routed.json --fasm work/cw305_top.fasm --sdf work/cw305_top.sdf --log work/2_nextpnr.log
python3 patch_fasm_tq.py work/cw305_top.fasm work/cw305_top_tq.fasm
python3 $XRAY/utils/fasm2frames.py --part $PART --db-root $DB work/cw305_top_tq.fasm > work/cw305_top.frames 2> work/3_fasm2frames.log
$XRAY/build_ssd/tools/xc7frames2bit --part_file $DB/$PART/part.yaml --part_name $PART --frm_file work/cw305_top.frames --output_file work/cw305_top.bit > work/4_frames2bit.log 2>&1
ls -la work/cw305_top.bit
