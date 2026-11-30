Description: PRINCE CW305 vehicle — build record
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# PRINCE CW305 vehicle — build record

Date: 2026-07-30
Part: `xc7a35tftg256-2` (CW305, Artix-7 A35T)

Purpose: a second SCA vehicle whose cipher datapath contains **no registers**, so
that every joule it spends is L2 (combinational cells) or L3 (routed
interconnect). The AES vehicle cannot answer the glitch-energy question cleanly
because its state registers dominate L1 and give a 16/16 result that is partly
tautological (AD3-3).

The predecessor directories remain untouched and read-only; the CW305 wrapper
RTL was **copied** out of `cw305_aes_opensource_2026-07-22/rtl/`, not modified in
place.

---

## 1. What the pasted source actually was

The hand-written `PrinceLUT.v` supplied as the starting point is a **simplified**
PRINCE, not PRINCE. Verified against a reference implementation that passes all
five published test vectors (`sca/ref_prince.py`).

Correct in the original:

* S-box LUT4 INITs `5473/F322/131F/62C7` rebuild the PRINCE S-box exactly.
* Inverse S-box INITs `61F1/7632/231F/90B7` rebuild the PRINCE inverse S-box exactly.
* The forward M-layer index triples are exactly `SR(M'(x))`.
* Whitening `Msg ^ Key[63:0] ^ Key[127:64]` is right: PRINCE adds `k0` outside
  the core and `k1` with `RC0 = 0` as the first core operation, and both fold
  into one LUT3.

Three functional defects (`sca/check_luts.py`, `sca/check_aspasted.py`):

| # | Defect | Effect on KAT vector 5 |
|---|---|---|
| 1 | Reflection rounds reuse the middle layer's **plain `M'`** table, so the inverse ShiftRows is missing | — |
| 2 | Datapath stops after one reflection round (`assign Cipher = L8`); rounds 2–5 commented out | HD 33 from PRINCE |
| 3 | Final `k0'` whitening absent | — |
| | with (2) and (3) fixed but (1) still present | HD 21 from PRINCE |
| | all three fixed | **exact match** |

Defect 1 is the subtle one: plain `M'` is genuinely correct for the *middle*
layer (PRINCE middle = S, `M'`, S⁻¹), which is why reusing the table in the
reflection rounds looks plausible.

Two further problems in the wrapper module:

* `assign Cipher = Cipher;` collides with `PLcore`'s drive of the same net.
* `defparam X.INIT = ...` on primitives does not survive yosys.

## 2. The corrected core

`rtl/gen_princelut.py` emits `rtl/PLcore.v`. All tables are derived from the
KAT-validated reference at generation time, so there is a single source of truth
and no hand transcription.

* 2241 LUTs: 1408 LUT3, 832 LUT4, 1 LUT2
* 11 rounds + whitening + closing add, ≈33 levels of logic
* every LUT carries `(* keep *)` — the round constants are literals, so without
  it constant folding collapses each key-add LUT3 to a LUT2 and rewrites the
  combinational depth, which is the quantity the glitch experiment measures
* `defparam` replaced by `#(.INIT(...))` parameter overrides
* RLOC strings dropped: they were inside `//synthesis` comments and already inert

`rtl/prince_core.v` wraps it in the same `load_i` / `busy_o` handshake the CW305
register file already drives for AES, so `cw305_reg_aes` and
`cw305_usb_reg_fe` are reused unchanged. Evaluation is confined to exactly one
clock cycle:

```
edge 0 (load_i) : Msg_r / Key_r change -> the whole cloud begins settling
  one cycle     : glitches propagate and resolve; busy_o high; tio_trigger high
edge 1          : Cipher captured into ct_r, busy_o drops
```

PRINCE is a 64-bit block with a 128-bit key; the register file is 128 bits wide
on both text ports, so the plaintext travels in the low half and the ciphertext
returns in the low half with the high half zeroed.

## 3. Verification

Three independent levels, all passing:

| Level | Script | What it proves |
|---|---|---|
| reference | `sca/ref_prince.py` | the model itself matches the 5 published PRINCE vectors |
| netlist | `sca/kat_netlist.py` | parses the emitted LUT primitives and evaluates the DAG gate by gate — S-box comes from INIT words, linear layers from wiring. 5 published + 24 random vectors |
| USB | `sca/tb_usb_prince.v` | drives the real register interface byte-at-a-time and reads `REG_CRYPT_CIPHEROUT`. All 5 vectors |

Two testbench-only issues surfaced at the USB level, both fixed in the
testbench, neither a DUT defect:

* **CDC race.** `REG_CRYPT_GO` crosses to the crypto domain through `cdc_pulse`
  and arrives before the 128-bit key/text 2-stage synchronisers settle. Firing
  GO immediately latches a stale operand. Fixed with 20 idle cycles before GO.
* **Bus contention.** `cw305_usb_reg_fe` registers its read strobe, so the DUT
  keeps driving `usb_data` for several cycles after `usb_rdn`/`usb_cen` release.
  Writing into that window collides: bits driven 1 by the testbench against 0 by
  the DUT resolve to X. The symptom was pathognomonic — `Key_r` showed X exactly
  on the bits being written as 1 and 0 where written 0. Fixed with 10 cycles of
  bus turnaround. The AES testbench never hit this because it reads only once,
  at the very end.

## 4. Flow

`flow/run_flow.sh`, mirroring `cw305_aes_opensource_2026-07-22` so the two
vehicles are comparable: same part, same chipdb, same nextpnr, same
fasm2frames/frames2bit tail. Only the crypto core is substituted.

```
yosys 0.65+7 (oss-cad-suite)  ->  nextpnr-xilinx  ->  .fasm  ->  .frames  ->  .bit
```

Three deviations from the recorded AES flow, each forced:

1. The AES `synth.ys` loads only `cells_xtra.v` and dies on `IBUFG` (its own
   `work/synth.log` records this). Both `cells_sim.v` and `cells_xtra.v` are
   loaded here.
2. The system yosys is 0.9 (2019), too old to emit JSON nextpnr-xilinx accepts.
   The oss-cad-suite 0.65 build is used.
3. `nextpnr-xilinx` has no `IBUFG` bel type. The pad is already pinned to the
   clock-capable F5 (`IO_L13P_T2_MRCC_35`), and IBUFG/IBUF are port-identical,
   so `chtype -set IBUF t:IBUFG` retypes the cell after synthesis rather than
   editing the vendor `clocks.v`.

The upstream `openflow_35t/cw305_io.xdc` sets IOSTANDARD on `usb_clk`,
`pll_clk1` and `tio_clkin` but never assigns a PACKAGE_PIN, so the IBUFG had no
pad to bind to. `flow/cw305_io_prince.xdc` appends the three pins (F5, N13, N14)
from the ChipWhisperer master constraints.

### Results

| Metric | Value |
|---|---|
| SLICE_LUTX | 3395 / 65200 (5 %) |
| SLICE_FFX | 1071 / 65200 (1 %) |
| CARRY4 | 22 |
| Max frequency, `crypt_clk` | 33.50 MHz (PASS at 12.00 MHz) |
| Max frequency, `usb_clk_buf` | 85.83 MHz (PASS at 12.00 MHz) |
| `prince_cw305.fasm` | 2 325 422 B |
| `prince_cw305.bit` | 2 192 204 B |
| `prince_cw305.sdf` | 4 587 431 B — 16 375 IOPATH, 19 432 INTERCONNECT |

`crypt_clk` at 33.5 MHz is the unrolled combinational cloud; it is the critical
path, as expected for 33 levels of logic, and has ample margin at the 12 MHz
target.

Both SDF annotation classes are present, so the L2 (IOPATH) / L3 (INTERCONNECT)
split used on the AES vehicle transfers directly.

## 5. Not yet done

The glitch-energy measurement itself. That needs the fasm2bels step to produce a
physical netlist for CVC:

* conda env `f4pga_xc_fasm2bels`, the 442 MB `xc7a35tftg256-2_channels.db`, and
  the three recorded fasm2bels source patches
* `build_pinmap.py` equivalent to generate the RTL-port to physical-pad shim
* two SDF annotations (IOPATH vs INTERCONNECT) and per-trace CVC runs
* `vcd2saif_filtered.py` with the PRINCE net map for the per-net 100 ps sidecars

Only then can the α sweep and the first-round CPA (`k0 ^ k1`, 4 bits per nibble,
16 nibbles) be run on this vehicle.
