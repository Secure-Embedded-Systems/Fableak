Description: PRINCE, second placement-and-route seed (2026-09-21)
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# PRINCE, second placement-and-route seed (2026-09-21)

Same RTL, flow, scripts, key, and N=1000 plaintext campaign as `prince_cw305_2026-07-30`
(seed 1, nextpnr default). Only change: `nextpnr-xilinx --seed 2`. Driver: `run_seed2.sh`
(45 min on 14 cores: flow 27 s, fasm2bels 25 s, campaign 3 x ~5 min, analyses ~2 min).

## Physical difference
| | seed 1 | seed 2 |
|---|---|---|
| cells placed on a different BEL | — | 5195 of 5308 (97.9 %) |
| INTERCONNECT arcs (nextpnr SDF) | 21 256 | 21 333 |
| arcs resolved to the physical netlist | 15 197 (71.5 %) | 15 244 (71.5 %) |
| route delay max / median | 3730 / 764 ps | 3815 / 720 ps |
| zero-delay arcs after translation | 972 (6.4 %) | 997 (6.5 %) |
| LUT6_2 lowered by fasm2bels / combinational nets scored | 4680 / 9743 | 4384 / 9151 |
| cell delays | 115–157 ps, 14 values | identical |

## Table III statistics (N=1000, round-1 cone unless stated)
| quantity | seed 1 | seed 2 |
|---|---|---|
| detection max\|t\|, whole design: L1 / L2 / L3 / L3-full | 7.87 / 2.62 / **6.64** / 6.72 | 7.87 / 2.50 / **2.59** / 3.10 |
| L3 residual after L1, max\|t\| | 6.48 | 2.48 |
| cone nets with >1 edge (L3) | 37.6 % | 37.7 % |
| glitch share G/T (L3 cone) | 0.522 | 0.519 |
| r(activity, hypothesis) L2 / L3 | +1.000 / +0.463 | +1.000 / +0.308 |
| r(glitch, hypothesis) L3 | −0.058 | −0.204 |
| median glitch width L2 / L3 (censored 1.28 ns) | 360 / 740 ps | 360 / 750 ps |
| nibbles at rank 0, L3 cone, eta 0 → 1 | 16 → 4 (16,16,12,8,7,6,6,4) | 16 → 4 (16,16,9,7,7,5,5,4) |

## Table II rows (residual control, eta=1, cone)
| trace | seed 1 | seed 2 |
|---|---|---|
| L3 raw | 4/16, mean rank 5.38 | 4/16, 6.19 |
| L3 \| L1 | 6/16, 5.31 | 4/16, 6.31 |
| L1 \| L3 (cone total) | 2/16, 7.31 | 0/16, 7.69 |
| corr(L1, L3 cone), per-nibble mean | +0.10 | +0.10 |
| eta=0: L3 \| L1 | 16/16 (degenerate) | 16/16 (degenerate) |

## Reading
1. **Robust across placements:** the cone recovery and its eta dependence (16/16 → 4/16), the
   glitch share (~0.52), the glitch widths, the residual control's verdict (L3 recovery
   survives removal of L1: 4 → 4 on seed 2, 4 → 6 on seed 1; the seed-1 rise is seed-specific,
   so the claim is "survives", never "rises"),
   the 71.5 % arc-resolution rate, the 115–157 ps cell delays. (L1 and the L2 cone are byte-identical
   between the two runs by construction, so their agreement is not a replication.)
2. **Placement-dependent:** whole-design L3 detection. Seed 1 reports 6.64 (above 4.5),
   seed 2 reports 2.59 (below). The whole-design scalar sums every combinational net (9743 on
   seed 1, 9151 on seed 2; fasm2bels lowered 4680 vs 4384 LUT6_2) whose glitch pattern depends on
   the routing instance; seed 1's 6.64 came from one partition (bit 29) that reads -0.07 on seed 2,
   and the 64 per-partition L3 t-values correlate at -0.03 across seeds while L1's correlate at
   +1.000. The cone (64 named nets) does not carry this.
   The paper's Table III detection row therefore holds for one placement only and must say so.
3. r(activity, hypothesis) on the L3 cone falls from 0.463 to 0.308 and r(glitch, hypothesis)
   from −0.058 to −0.204: the route stream's alignment with the HW hypothesis is also
   placement-dependent, while the rank-0 count at eta=1 is not (4/16 both).

Outputs: `results_seed2_n1000/{A_tvla,B_cpa,D_glitch_audit,E_sdf_audit,residual_control}.txt`,
`build/n1000_{l2,l3,full}.npz`, `build/prince_cw305_routed.json`, logs `build/0_*.log`.

## Validation (2026-09-21)
FPGA panel: AMBER -> see fableak_loop_2026-09-21/reviews/seed2_validation_fpga.md (implement PASS, capture PASS,
two seed-specific paper numbers: the 6.64 detection and the 4 -> 6 rise). Runtime annotation evidence:
build/verilog.log 0 errors, KAT CT=af1376a708b2b4fb; L3 cone 48 occupied bins vs L2's 3.
