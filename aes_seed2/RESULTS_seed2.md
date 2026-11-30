Description: AES, second placement-and-route seed (2026-09-21)
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# AES, second placement-and-route seed (2026-09-21)

Same synthesis JSON (`openflow_35t/cw305_top.json`, Yosys 0.50+56 9106d6b3b), same XDC, chipdb,
fasm2bels, testbenches (`tb_cpa_l2/l3.v`), key, and per-net capture (`worker_rounds.py`) as seed 1
(`cw305_aes_opensource_2026-07-22` + `aes_naive_sca_L1L2L3_2026-07-27`). Only change:
`nextpnr-xilinx --seed 2` (the first run is the nextpnr default RNG state, not `--seed 1`, which
would give a third placement). N = 1000 traces = the first 1000 plaintexts of `rounds_pts.txt`, i.e. the
same plaintexts in the same order as seed 1's ids 0..999. Driver `run_aes_seed2.sh` (43 min on 14
workers: nextpnr 16 s, fasm2bels 19 s, campaign 41 min, analyses 1 min).

## Physical difference
| | seed 1 | seed 2 |
|---|---|---|
| cells placed on a different BEL | — | 5372 of 5539 (97.0 %) |
| post-pack checksum (same object) | 0x5a40ccd3 | 0x5a40ccd3 |
| post-place / post-route checksum | 0xc1b6d25e / 0xb6b513ff | 0xa0d95e53 / 0x047a13b8 |
| max frequency aes_clk, post-place / post-route | 60.15 / 88.05 MHz | 60.97 / 78.33 MHz (both PASS at 12 MHz) |
| INTERCONNECT arcs (nextpnr SDF) | 25 396 | 25 545 |
| arcs resolved to the physical netlist | 19 383 (76.3 %) | 19 478 (76.2 %) |
| zero-delay arcs after translation | 880 (4.5 %) | 991 (5.1 %) |
| route delay median / max | 720 / 4534 ps | 726 / 3618 ps |
| physical netlist LUT6_2 / FDRE / CARRY4 | 4968 / 1669 / 23 | 4968 / 1669 / 23 |
| net map nets / distinct L3 loads | 5527 / 119 | 5527 / 120 |
| driving-LUT set (128 state-FF drivers): L2 / L3 max\|t\|, bytes | 2.98 / 3.86, 1 / 0 | 3.04 / 3.61, 0 / 0 |
| NIST KAT (both annotations) | pass | pass |

## Paired statistics, N = 1000, window [2570, 2590) ns, same script (`aes_glitch_split.py`)
| quantity | seed 1 | seed 2 |
|---|---|---|
| whole-layer max\|t\|: L1 / L2 / L3 | 5.03 / 5.65 / 6.33 | 5.03 / 4.59 / 5.96 |
| key bytes at rank 0, whole layer: L1 / L2 / L3 | 16 / 1 / 11 | 16 / 0 / 11 |
| L3 mean rank | 1.3 | 16.3 |
| corr(L1, L3) | 0.54 | 0.49 |
| glitch share G/T: L2 / L3 | 0.54 / 0.68 | 0.52 / 0.67 |
| transitions per trace L1 / L2 / L3 | 64 / 2188 / 3165 | 64 / 2093 / 3092 |
| L3 function-only: max\|t\| / r(L1) / bytes | 3.13 / 0.04 / 0 | 3.04 / 0.04 / 0 |
| L3 glitch-only: max\|t\| / r(L1) / bytes | 6.91 / 0.55 / 13 | 5.45 / 0.50 / 11 |
| L3 \| L1 (residual): bytes / mean rank / max\|t\| | 0 / 99.6 / 5.44 | 2 / 84.9 / 4.72 |
| L3 glitch-only \| L1: bytes / mean rank / max\|t\| | 0 / 88.1 / 6.13 | 3 / 81.1 / 4.13 |
| L1 \| L3 (reverse): bytes | 16 | 16 |
| eta sweep, L3 raw: 0 / .25 / .5 / .75 / 1 | 0 / 8 / 11 / 11 / 11 | 0 / 8 / 10 / 11 / 11 |
| eta sweep, L3 \| L1 | 0 / 0 / 0 / 0 / 0 | 0 / 1 / 2 / 2 / 2 |

## Reading
1. **Reproduces across placements:** L3 whole-layer recovery (11/16 at N=1000 on both), its fall under the
   residual control to 0/16 at rank 99.6 and 2/16 at rank 84.9 against a raw 11/16, with the
   detection surviving on both (5.44 and 4.72),
   the reverse residual (16/16 both), the function-only stream undetected and recovering nothing
   on both, the glitch part carrying the recovery on both, the eta sweep endpoints (0 -> 11 on both),
   the glitch shares (0.52-0.54 / 0.67-0.68), corr(L1, L3) 0.49-0.54, all three whole-layer
   detections above 4.5 on both. The AES progressive verdict is not a property of one routing.
2. **Moves with placement:** the L3 mean rank at N=1000 (1.3 -> 16.3), the whole-layer L2/L3 peaks
   (5.65 -> 4.59, 6.33 -> 5.96; both stay above 4.5), and the residual's detection after L1
   (5.44 -> 4.72; glitch-only 6.13 -> 4.13), the whole-layer residual staying above 4.5 on both and the glitch-only residual falling below it on the second.
3. **Restricted net set reproduces.** Built from each seed's own physical netlist, the "driving
   LUTs" set is the same 128 logical nets on both placements: seed 1 gives L2 2.98 / L3 3.86 and
   seed 2 L2 3.04 / L3 3.61 (both below 4.5), with no byte at L3 on either seed and one at L2 on the first. (A first pass of this
   summary reported 40 nets on seed 2; that came from `aes_tvla_netset_check.py` reading seed 1's
   netlist through a project-root path, fixed 2026-09-21.)
4. **Not run:** `analyze_layers.py` and `independence.py` expect the older 4-window capture
   (`WIN["ct"] = 3`) and read cycle 3 of the 12-window archive; they are excluded from the driver.
   The validated pipeline is `aes_glitch_split.py` (+ `aes_tvla_netset_check.py`), run on both seeds
   at N=1000 (`results/` and `results/seed1_N1000/`).
5. L1 is byte-identical between seeds by construction (register stream, same plaintexts), so its
   5.03 / 16/16 agreement is not a replication.

Outputs: `results/aes_glitch_split.{txt,json}`, `results/aes_tvla_netset_check.{txt,json}`,
`results/seed1_N1000/` (paired seed-1 rerun), `data/rounds_archive.npz` (1000 x 12 x 5527),
`flow/cw305_sdfrun_{routed.json,fasm,sdf,phys.v,phys.sdf,l2_iopath.sdf}`, logs `flow/0_*.log`.

Failing bytes differ between seeds (seed 1 {1,5,6,7,11}, seed 2 {1,4,6,8,11}); the count reproduces, the identity does not. The L3 mean rank (1.3 -> 16.3) is a tail statistic driven by two bytes and is not quoted as a reproduced quantity; the whole-layer peaks are compared only by their side of 4.5.
