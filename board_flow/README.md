Description: open flow to a CW305 (XC7A35T) AES-128 bitstream that runs on the board
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# CW305 AES, open flow on the board

    ./run_board.sh                       yosys, nextpnr-xilinx, prjxray, bitstream
    python3 test_bit.py work/cw305_top.bit 20    program, register reads, known answers, 20 traces

## What the earlier open-flow bitstream lacked

    clock pins       usb_clk F5, pll_clk1 N13, tio_clkin N14 were not in the XDC
    clock glue       rtl/clocks_board.v: BUFGCTRL on usb_clk and pll_clk1, PLL1 forwarded to tio_clkout
    yosys version    0.50+56 (tools/oss-cad-suite); 0.65+7 leaves the byte-indexed register writes undriven
    tristate pins    nextpnr-xilinx omits OLOGIC ZINV_T1, so IOBUF T is inverted; patch_fasm_tq.py adds it

## Result (2026-09-23)

    IDENTIFY 2e, key readback exact, KAT 20/20, trigger and 10 MHz clock-out seen by the CW-Lite
    work/cw305_top.fasm, .sdf, cw305_routed.json  the placement behind the bitstream
    sim/tb_usb.v                                  register protocol test, RTL and synthesized netlist
