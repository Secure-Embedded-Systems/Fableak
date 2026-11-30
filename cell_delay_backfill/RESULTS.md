Description: Cell-delay backfill (CARRY4, MUXF7, MUXF8): results and verdict
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# Cell-delay backfill (CARRY4, MUXF7, MUXF8): results and verdict

Date: 2026-09-22. Folder: `cell_delay_backfill_2026-09-22/`. Commands: `README.md`.
Task: panel_v55_fpga.md section 4. Nothing in the original campaign folders was modified;
no paper file was edited.

## 1. What was wrong, precisely

Three separate facts, each checked on disk:

1. **nextpnr-xilinx does emit cell delays for these cells.** `prince_cw305.sdf` (nextpnr, `--sdf-cvc`)
   carries 22 `CELLTYPE "CARRY4"` blocks with 418 IOPATH arcs and 339 `CELLTYPE "SELMUX2_1"`
   blocks with 1017 arcs; the AES `cw305_sdfrun.sdf` carries 23 CARRY4 blocks with 437 arcs.
   Their values are the slicel.sdf slow-corner maxima within a few ps (e.g. S0->CO3 508 ps,
   CYINIT->O3 642 ps, F7 0->OUT 216-218 ps). The paper sentence "nextpnr emits no cell delay
   for the carry chains or the F7 and F8 multiplexers" is therefore wrong as a statement about nextpnr.
2. **The translator dropped them.** `flow/build_l2_iopath_sdf.py` accepts only `SLICE_LUTX` and
   `CARRY4` celltypes (SELMUX2_1 is skipped outright), and its CARRY4 site lookup keys on bel letter
   "A" while the fasm2bels instance name (`..._SLICE_X56Y74_CARRY4`) carries no letter, so all 22
   CARRY4 blocks resolve to nothing. Output: 3764 LUT6_2 blocks, 15 672 arcs, nothing else.
3. **The CVC CARRY4 model could not have taken an arc anyway.** `cvc_models.v` `CARRY4` has no
   `specify` block (LUT6_2, MUXF7, MUXF8 have one). CVC annotates an IOPATH only onto a matching
   specify path and reports `ERROR [1369]` otherwise, so the "silently ignored" worry does not
   apply to this simulator; a missing arc shows up in the compile log.

## 2. What was done

| step | PRINCE (seed 1) | PRINCE (seed 2) | AES |
|---|---|---|---|
| CARRY4 / MUXF7 / MUXF8 instances in the physical netlist | 22 / 279 / 60 | 22 / 279 / 60 | 23 / 0 / 0 |
| arcs backfilled from slicel.sdf (slow-corner max) | 792 + 837 + 180 = 1809 | 1809 | 828 |
| LUT6_2 part of the SDF | byte-identical to the original (38 261 lines) | byte-identical | byte-identical (40 897 lines) |
| CVC model change | CARRY4 gets the 36 database specify paths | same | same |
| **annotated arcs, before -> after** (`+sdfverbose`, `delay set to` lines) | **15 672 -> 17 481** (LUT6_2 15 672; CARRY4 792; MUXF7 837; MUXF8 180); 0 SDF errors | 15 749 -> 17 558 | **18 452 -> 19 280** (CARRY4 828); 0 SDF errors |
| functional check | CT identical before/after on the KAT plaintext | -- | NIST KAT 69c4e0d8... passes before and after; 2159/2159 ciphertexts equal the archive |
| cell-delay population (E audit) | 14 values, 115-157 ps -> **57 values, 94-642 ps**; LUT arcs unchanged; mode 123 ps (51.6 % of arcs, was 57.6 %) | same values | LUT 18 452 arcs unchanged + 828 carry arcs 114-642 ps |

Arcs taken (ps, slow-max, slicel.sdf): CARRY4 CIN->CO0..3 271/157/228/114, CIN->O0..3 222/334/239/313,
S0->O0 223, S1->O1 205, S2->O2 226, S3->O3 227, S_i->CO_j and S_i->O_j (j>i) 292-618, CYINIT->* 482-642;
F7AMUX 190/193/276, F7BMUX 217/223/296, F8MUX 104/94/273 (I0, I1, S -> O). Port renames for the CVC
models: CIN->CI, S0->S[0], O0->O[0], CO0->CO[0]; mux 0->I0, 1->I1, S0->S, OUT->O. DI->CO has no arc in the
database and stays at zero delay (stated, not hidden).

Runtime (16-core machine, 12 workers): PRINCE cell-delay campaign N=1000: 341 s (1.1 s per
simulation); FULL campaign 341 s; L3 re-run 466 s; AES L2 re-capture, 2159 traces: 43 min
(10.5 s per simulation + VCD parse); fixed-classifier captures 3 x 12-16 min and seed-2 campaign
16 min on a machine shared with other users' jobs from 02:00; analyses a few minutes each.
Total simulation about 2 h 10 min wall, of which about 70 min on an idle machine.

Reproducibility gate: the L3 (routing) campaign re-run here is byte-identical to the
2026-07-31 capture in every array (S, Tcone, Xcone, P, widths), and the paper's stored plaintexts
equal the seed-20260731 stream. The pipeline therefore reproduces the paper before anything is changed.

## 3. Load class for MUXF7 / MUXF8 (task step 3)

`tvla_campaign.net_classes()` charges MUXF7/MUXF8 outputs at C_LUT = 1.0. The database ratio,
same method as C_reg and C_cell[CARRY4] (slow-corner max delay over the LUT6 0.124 ns anchor):

| cell | data arcs (I0, I1 -> O) mean | ratio | all three arcs (incl. S -> O) | ratio |
|---|---|---|---|---|
| F7AMUX | 0.1915 ns | **1.54** | 0.2197 ns | 1.77 |
| F7BMUX | 0.2200 ns | **1.77** | 0.2453 ns | 1.98 |
| F8MUX  | 0.0990 ns | **0.80** | 0.1570 ns | 1.27 |

Whether it can change a reported number: no. On PRINCE the round-1 cone is driven by LUT6_2
only (depth 1: 256 LUT6_2 inputs, depth 2: 194 FDRE; same on seed 2), so no cone number sees a
mux. In the whole-design scalar the 339 mux outputs contribute one transition per trace inside
the evaluation window (a host-interface read mux at 44.2 ns after the load edge; see 4.1), so
re-weighting it by 1.54-1.77 instead of 1.0 changes L2 by at most 0.8 in a scalar of 17 843
(0.004 %), a constant offset across traces that a Welch test or a Pearson correlation cannot see.
AES has no MUXF7/MUXF8. Recommended: keep C_LUT for the muxes in the code, state the ratio in the
artifact as a documented alternative.

## 4. PRINCE, seed 1 (N=1000, same key and plaintexts as the paper)

### 4.1 Raw capture, old versus new

| array (`n1000_l2.npz`) | result |
|---|---|
| S (whole-design L1/L2/L3 scalars) | identical, all 1000 traces (L2 mean 17 843.0 both) |
| Tcone (64 cone nets, transitions) | identical |
| Xcone (cone, 50 ps bins) | identical |
| widths (gap histogram, 14 468 901 gaps) | identical |
| P (whole-design power, 100 ps bins) | one transition per trace moved from bin 44.2 ns to 44.4 ns (an F7BMUX output, +223 ps); every other bin identical |
| `n1000_full.npz` (cells + routes) | S, Tcone, Xcone, widths identical; P differs in the same one bin per trace |

Why nothing moves: the cone and its fan-in are LUT and FDRE only; the 22 CARRY4 sit in the
host-interface counters, and the 339 muxes in the register-file read path, outside the cipher.
Inside the evaluation window the single-trace test shows 8 of 176 CARRY4 outputs switching
(16 edges before, 24 after) and 1 of 339 mux outputs switching once; the whole window holds
about 18 200 combinational edges.

### 4.2 Every number, side by side (paper scripts unchanged)

| quantity (Table IV row or text) | paper / 2026-07-31 | backfilled | changed? |
|---|---|---|---|
| Detection max\|t\|, whole design: L1 / L2 / L3 / L3-full | 7.87 / 2.62 / 6.64 / 6.72 | 7.87 / 2.62 / 6.64 / 6.72 | no |
| L2 after L1 regressed out; L3 after L1 | 2.67 / 6.48 | 2.67 / 6.48 | no |
| Glitch share G/T, cone: L2 / L3 / full | 0.000 / 0.522 / 0.507 | 0.000 / 0.522 / 0.507 | no |
| cone nets with >1 edge: L2 / L3 / full | 0.0 % / 37.6 % / 36.1 % | same | no |
| whole-design nets with >1 edge: L2 / L3 / full | 84.7 % / 89.7 % / 90.7 % | same | no |
| gap widths L2 / L3 / full (median) | 360 / 740 / 760 ps | same | no |
| r(activity, hypothesis) per nibble, L2 / L3 | +1.000 / +0.463 | same | no |
| Nibbles at rank 0, L2 cone, eta 0 -> 1 | 16/16 at every eta | 16/16 | no |
| Nibbles at rank 0, L3 cone, eta 0 -> 1 | 16,16,12,8,7,6,6,4 | same | no |
| FULL cone, eta 0 -> 1 | 16,16,12,7,6,5,5,3 | same | no |
| whole-design CPA L1 / L2 / L3 / full | 1 / 2 / 1 / 0 of 16 | same | no |
| residual control, eta=1, cone: L3 raw / L3\|L1 / L3\|L2 / L2\|L3 / L1\|L3cone | 4 (5.38) / 6 (5.31) / 0 (15.0) / 15 (0.06) / 2 (7.31) | same | no |
| corr(L1,L3) / corr(L2,L3), whole-design | -0.040 / +0.0099 | same | no |
| per-nibble mean corr, eta=1: r(L1,L3) / r(L2,L3) / r(L3,hyp) / r(L2,hyp) | +0.101 / +0.463 / +0.463 / +1.000 | same | no |
| cell-delay population (Table I / text "115-157 ps") | 14 values, 115-157 ps | 57 values, 94-642 ps (LUT arcs 115-157 unchanged) | **yes, text only** |

### 4.3 Side finding: CARRY4 outputs never entered the whole-design scalar

`tvla_campaign.net_classes()` reads the CARRY4 `.O({...})` / `.CO({...})` ports with a regex that
stops at the first `)`, so it stores the concatenation string `{D_CY, C_CY, B_CY, A_CY}` as a
net name (44 such keys, none a VCD net). The 176 CARRY4 output nets therefore never counted in
the paper's whole-design L2/L3 scalars; "44 nets carry the carry factor ... no carry-chain net
toggles inside the evaluation window" in RESULTS.md (2026-07-31) is this artefact. Re-capture with
those nets tracked (`campaign_scalar_fixedcls.py`, before-backfill L2 sim, backfilled L2 sim, L3 sim):

| simulator | scalar | max\|t\| (null p95) | nibbles at rank 0 | mean | CARRY4 edges per trace | mux edges per trace |
|---|---|---|---|---|---|---|
| L2 sim, paper SDF | L2, paper definition (no CARRY4 nets) | 2.62 (3.35) | 2/16 | 17 843.0 | 16 (every trace) | 1 (every trace) |
| L2 sim, paper SDF | L2 with the 176 CARRY4 nets | 2.62 (3.36) | 2/16 | 17 889.8 | | |
| L2 sim, backfilled | L2, paper definition | 2.62 (3.36) | 2/16 | 17 843.0 | 24 (every trace) | 1 (every trace) |
| L2 sim, backfilled | L2 with CARRY4 nets | 2.62 (3.40) | 2/16 | 17 913.2 | | |
| L3 sim (routing) | L3, paper definition | 6.64 (3.37) | 1/16 | 1.9285e8 | 30 (every trace) | 1 (every trace) |
| L3 sim (routing) | L3 with CARRY4 nets | 6.64 (3.34) | 1/16 | 1.9308e8 | | |

The paper-definition scalars from this capture equal the stored `n1000_l2` / `n1000_l3` S columns
exactly (check line in `results/scalar_fixedcls.txt`). The carry-chain edges inside the window
are the same count on every trace (16 before the backfill, 24 after; 30 under route delays):
data-independent host-counter activity. Adding them shifts every trace by the same constant
(corr(with, without) = 1.000000), so the whole-design detection (2.62 / 6.64) and the whole-design
CPA (2/16, 1/16) are unchanged to the printed digit. The backfill raises the CARRY4 edge count
from 16 to 24 per trace (carry-chain glitches now appear, as on AES), still constant across traces.
Verdict: the classifier defect should be fixed in the artifact for hygiene; it changes no number.

## 5. PRINCE, seed 2

Same backfill on the seed-2 placement (`prince_cw305_seed2_2026-09-21`): 22 CARRY4, 279 MUXF7,
60 MUXF8; annotated arcs 15 749 -> 17 558, 0 SDF errors; LUT part byte-identical; cone fan-in
LUT6_2 and FDRE only (depth 1: 256 LUT6_2 + 2 FDRE, depth 2: 192 FDRE). Cell-delay campaign
re-run at N=1000 on the seed-2 plaintexts (seed 20260731, equal to the stored `pts`): 934 s
under a shared machine.

| array / number | seed-2 paper capture | backfilled | changed? |
|---|---|---|---|
| S, Tcone, Xcone, widths | -- | identical | no |
| P (100 ps bins) | -- | one edge per trace moved 44.2 -> 44.4 ns (same F7BMUX as seed 1) | timing trace only |
| Detection max\|t\|, whole design, L2 (Table IV "2.50") | 2.50 (null p95 3.39) | 2.50 (3.35) | no |
| cone glitch share G/T, L2 | 0.000 | 0.000 | no |
| L2 mean scalar | 17 015.4 | 17 015.4 | no |

## 6. AES (CARRY4 only)

Archive rebuilt with the backfilled cell-delay stream T2 (2159 traces, archive order, same
plaintexts) and the original routing stream T3. Window 11 ([2570, 2590) ns, the ciphertext-latch
cycle that Tables II/III use) and window 1 (round 1) are **identical to the original capture in
every net and every trace**; the CARRY4 nets differ only in other cycles:

| window (20 ns cycles from 2350 ns) | CARRY4 edges, original | backfilled | nets differing |
|---|---|---|---|
| 0 | 4 318 | 30 226 | 6 |
| 1 (round 1) | 21 590 | 21 590 | 0 |
| 2 | 15 113 | 23 749 | 2 |
| 3 | 15 113 | 15 113 | 0 |
| 4 | 19 431 | 32 385 | 5 |
| 5 | 17 272 | 17 272 | 0 |
| 6 | 19 431 | 28 067 | 2 |
| 7 | 17 272 | 17 272 | 0 |
| 8 | 19 431 | 49 657 | 9 |
| 9 | 43 180 | 43 180 | 0 |
| 10 | 19 431 | 36 703 | 4 |
| 11 (ciphertext latch, the paper's window) | 15 113 | 15 113 | 0 |

Summed over the encryption the carry-chain glitch edges (T - F) rise from 56 134 to 159 766 across
the 115 CARRY4 nets (yosys `alumacc` adders of the host-interface logic); non-CARRY4 entries are
identical in every window. The paper's window holds no changed entry, so every AES number below
reproduces exactly.

| quantity (paper) | paper (N=2159) | backfilled | changed? |
|---|---|---|---|
| max\|t\|, whole layer, L1 / L2 / L3 | 6.28 / 6.11 / 8.87 | 6.28 / 6.11 / 8.87 | no |
| max\|t\|, driving LUTs, L2 / L3 | 3.18 / 4.39 | 3.18 / 4.39 | no |
| key bytes, whole layer, L1 / L2 / L3 | 16 / 5 / 15 of 16 | 16 / 5 / 15 | no |
| key bytes, driving LUTs, L2 / L3 | 0 / 0 | 0 / 0 | no |
| glitch share, L1 / L2 / L3 (count) | 0 % / 54 % / 68 % | 0 / 54.0 / 68.2 % | no |
| L3 function-only / glitch-only: max\|t\|, bytes | 3.34, 0/16 / 9.02, 15/16 | same | no |
| L3 \| L1: bytes, mean rank, max\|t\| | 1/16, 58.9, 7.52 | same | no |
| L3 glitch-only \| L1: bytes, mean rank, max\|t\| | 2/16, 69.4, 7.68 | same | no |
| corr(L1, L3) / corr(L2, L3) | 0.481 / 0.358 | same | no |
| eta sweep L3 raw, 0 -> 1 | 0, 11, 14, 14, 15 | same | no |

## 7. Verdict on the paper statements

1. **"Under cell delays, no net of the cone glitches."** Holds unchanged (cone G/T = 0.000, 0.0 % of
   cone nets with >1 edge, on 1000 traces with all cell arcs annotated). The mechanism stated in the
   paper is also confirmed structurally: the cone's two-level fan-in holds only LUT6_2 and FDRE.
2. **Table IV, L2 rows** (2.62 / 2.50 detection, G/T 0.000, r = +1.000, 16/16 at every eta): unchanged.
3. **AES L2 5/16 and 6.11** (and 54 % glitch share, 3.18 driving-set peak): unchanged.
4. **"nextpnr emits no cell delay for the carry chains or the F7 and F8 multiplexers ... switch at zero
   cell delay."** The second half was true of the runs; the first half is false. nextpnr emits them;
   the translation to the physical netlist and the CVC carry model dropped them. With the backfill the
   sentence is no longer needed at all. Table I "cell delay, IOPATH (LUT6_2 only)" becomes "cell delay,
   IOPATH (LUT6_2, CARRY4, MUXF7, MUXF8)".
5. **"against cell delays of 115-157 ps"** (Sec. Vehicles) and the 42 ps spread argument: the LUT arcs
   keep 115-157 ps; the annotated population now spans 94-642 ps over 57 values. Any sentence that
   quotes 115-157 ps as *the* cell-delay range must say "lookup-table cell delays".
6. Limitations: "90 % of the cell arcs, on PRINCE ... 86 %" resolved. With the backfill, every cell
   arc the database carries is annotated (17 481 of 17 481 on PRINCE, 19 280 of 19 280 on AES); the
   only zero-delay cell paths left are DI->CO of CARRY4, for which the database has no arc.

Replacement sentences (Schaumont plain style; for the author to place, not edited into the paper):

- Table I, L2 delay source: "cell delay, IOPATH (LUT6_2, CARRY4, MUXF7, MUXF8)".
- Sec. Vehicles: "AES carries a median nextpnr route delay of 720 ps and PRINCE 764 ps; the slowest arc
  reaches 4534 ps on AES and 3815 ps on PRINCE. Lookup-table cell delays span 115 to 157 ps. Carry and
  multiplexer arcs span 94 to 642 ps."
- Root cause on PRINCE: "No state is held inside the PRINCE substitution cone. The cone and its
  two-level fan-in hold lookup tables and registers only. Under cell delays, no net of the cone glitches.
  Every cell arc in the database is annotated, including the carry chains and the F7 and F8
  multiplexers, and the result does not move."
- Limitations, replacing the cell-arc coverage clause: "Delay translation resolves 76 % of the
  interconnect arcs on AES and 71.5 % on PRINCE, the rest running at zero delay, a lower bound on skew.
  Every cell arc the database carries is annotated; the carry-chain DI to CO path has no database arc
  and runs at zero delay."
- Artifact note (not paper): the whole-design PRINCE scalar omits the 176 CARRY4 outputs through a
  parsing defect in `net_classes()`; see section 4.3 for the effect once they are counted.

## 8. Files

- `prince/build/prince_cw305_l2_iopath_backfill.sdf`, `prince_cw305_full.sdf` (merged), `cl2_before.log`,
  `cl2_backfill.log`, `clf_backfill.log` (arc counts), `n1000_{l2,full}.npz` (new), `n1000_{l2,full,l3}_orig.npz`,
  `n1000_l3_rerun.npz` (gate), `scalar_fixed_{l2_before,l2,l3}.npz`
- `prince/results/{A_tvla,B_cpa,D_glitch_audit,E_sdf_audit,residual_control,scalar_fixedcls}.txt`, `prince_residual_control.json`
- `prince_seed2/build/...` (same layout), `prince_seed2/results/`
- `aes/flow/cw305_sdfrun_l2_iopath_backfill.sdf`, `cl2_before.log`, `cl2_backfill.log`; `aes/data/rounds_archive.npz` (T2 new, T3 original);
  `aes/results/{aes_glitch_split,aes_tvla_netset_check}.{txt,json}`
- `prince/flow/build_l2_iopath_sdf_backfill.py` (the extended translator; also used for AES and seed 2 via `DESIGN=`)
