# Capture build and simulator audit, 10 October 2026

This note records existing sources and logs. No capture or simulator test was rerun.
The copied shell files contain historical absolute paths; they document the run settings rather than provide a relocated turnkey build.

- Device: Artix-7 xc7a35tftg256-2. Placements: nextpnr default random state and --seed 2.
- AES: Yosys 0.50+56, documented by the seed-2 driver reusing the original synthesis JSON. The original synthesis file uses -flatten -nobram -nosrl -nowidelut.
- PRINCE: Yosys 0.65+7; run_flow.sh uses -flatten -nosrl -nobram -nodsp. Other pinned versions are in artifact/flow/TOOLS_versions.md.
- AES modeled cipher clock: 20 ns. The captured physical netlist connects its cipher BUFGCTRL I0 to LIOB33_X0Y97_IOB_X0Y97_I. dut_wrap.v maps the corresponding input pad to usb_clk, whose testbench half-period is 10 ns. The generic CVC model's comment saying I0 is pll_clk1 does not describe this AES pin mapping; its actual assign O = I0 does. The separate pll_clk1 stimulus has a 14 ns period and must not be mistaken for the connected cipher clock.
- PRINCE modeled cipher clock: 84 ns. Its cipher BUFGCTRL I0 is LIOB33_X0Y27_IOB_X0Y28_I, whose input pad maps to pll_clk1 with a testbench half-period of 42 ns. The USB clock remains 20 ns.
- CVC 7.00b compiles with +2012 and the layer define; stored drivers do not override default pulse cancellation. Its default gate/path algorithm is inertial. delaymode.log shows that a 124 ps gate and specify path both suppress 40 and 100 ps pulses and propagate 124 and 300 ps pulses. This is a simulator semantics check, not calibration against silicon or proof about every wire delay.
- Original LUT timing: nextpnr-derived IOPATH translated onto fasm2bels cell names. Audit carry/multiplexer arcs and PRINCE class-weight ratios: Project X-Ray artix7/timings/slicel.sdf. Unresolved interconnect arcs and unannotated clock-to-Q and carry DI-to-CO paths run with zero modeled delay.
- fasm2bels generation uses the stored physical netlists and pin-map/SDF translation scripts; seed-2 driver preserves --allow_orphan_sinks. See artifact/cell_delay_backfill/README.md for the carry model specify-path changes.

The source manifest preserves each copied file's original location and SHA-256. Primary CVC option documentation: https://github.com/cambridgehackers/open-src-cvc/blob/master/src/cvc_wrhelp.h (+noshow_canceled_e default).
