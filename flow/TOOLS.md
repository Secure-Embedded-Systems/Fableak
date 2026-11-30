Description: Open-source toolchain
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# Open-source toolchain

The whole flow is open source; no vendor EDA is required.

| stage | tool | role |
|---|---|---|
| synthesis / tech-map | yosys (synth_xilinx) | RTL -> LUT/FF/CARRY4 netlist |
| place & route | nextpnr-xilinx (router2) | routed design (JSON) |
| device / wire model | Project X-Ray (prjxray) | wire_intents, chipdb xc7a35t_ftg256.bin |
| timing back-annotation | make_cvc_sdf_*.py | cells-only IOPATH SDF for CVC |
| simulation | CVC (OSS-CVC 7.00b) | gate sim; zero-delay and SDF-annotated (glitch) |
| alt. simulator | Icarus Verilog (iverilog) | cross-check |
| analysis | python3 + numpy + matplotlib | CPA / TVLA / MI, figures |

Target device: Xilinx Artix-7 xc7a35t-ftg256 (modelled via Project X-Ray).

## Synthesis + P&R (full rebuild; committed netlists let the SCA reproduce without this)
    yosys -p 'read_verilog rtl/aes128.sv; synth_xilinx -family xc7 -flatten; write_verilog work/aes_xil.v'
    nextpnr-xilinx --chipdb $(TOOLS)/nextpnr-xilinx/xilinx/xc7a35t_ftg256.bin \
        --xdc design.xdc --json syn.json --write routed.json --router router2
    python3 flow/make_cvc_sdf_mac.py --sdf routed.sdf --routed-json routed.json \
        --sim-verilog work/mx_mac_rt_pnr_K4_sim.v --out work/mac_clean.sdf

Set TOOLS to the directory holding yosys/nextpnr-xilinx/CVC/iverilog:
    make TOOLS=/path/to/tools ...
