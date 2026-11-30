Description: FabLeak ESL letter: three missing analyses (2026-09-21)
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# FabLeak ESL letter: three missing analyses (2026-09-21)

All inputs are stored artifacts; nothing was re-simulated and no source folder was
modified. Every script writes its JSON/TXT next to itself.

| script | inputs | outputs |
|---|---|---|
| `prince_residual_control.py` | `prince_cw305_2026-07-30/build/n1000_{l2,l3,full}.npz` (S, Tcone, pts) | `prince_residual_control.{json,txt}` |
| `aes_glitch_split.py` | `aes_naive_sca_L1L2L3_2026-07-27/data/rounds_archive.npz` (T2, T3, ct; N=2159, window 11 = [2570,2590) ns), `netmap.json` via `analyze_layers.weights()` | `aes_glitch_split.{json,txt}` |
| `aes_tvla_netset_check.py` | same archive + `cw305_aes_opensource_2026-07-22/aes/cw305_sdfrun_phys.v` | `aes_tvla_netset_check.{json,txt}` |
| `mx_reduction_significance.py` | `mx_mac_3powermodels_2026-07-18/doc/summary_mac.json`, `work/multikey/perkey_{sdf,zero}.csv`, `traces/testvectors_LOG8_*.csv`, `sca/mx_formats.py` | `mx_reduction_significance.{json,txt}` |

## 10 October 2026 reconciliation

`panel_reconciliation_20261010.json` stores explicit PRINCE correlation definitions, AES first-placement 1000-trace five-fold results, the last-round carry-weight sweep, and the 3000-trace hardware check. The reproducible checker is `fableak_revision_20261008/reader_friendly/panel_reconciliation_20261010/check_reconciled_claims.py`.

The historical “negative control” label below describes the weak aggregate-register comparison. It is not a proof that registers contain no relevant key information. Four operand-bit predictors produce different residual recovery, and a small mean signed correlation can conceal nonzero per-nibble correlations. Hypothesis-containing cell comparisons remain explicit construction-based controls. Clock connections and stored inertial-delay tests are documented in `build_audit_20261010/`.

## 1. PRINCE residual control (negative control)
Round-1 cone (64 nets, per-nibble power, C_ROUTE=7536, C_LUT=1), L1 = whole-design
register scalar (the cone has no register), fit with intercept over the evaluation cycle.

| trace | eta=0 | eta=1 |
|---|---|---|
| L3 cone raw | 16/16 (mean rank 0.00) | 4/16 (5.38) |
| L3 cone given L1 | 16/16 (0.00) | 6/16 (5.31) |
| L2 cone raw | 16/16 | 16/16 |
| L2 cone given L1 | 16/16 | 16/16 |
| L3 given L2 (same nibble) | undefined (zero-variance residual: L2 and L3 cone are exactly proportional at eta=0) | 0/16 (15.00) -- regresses out the hypothesis itself (L2 cone == hypothesis, r=+1.000), same artefact as the AES `L3|HD16` row |
| L2 given L3 | undefined | 15/16 (0.06) |
| L1 raw / L1 given L3 | 1/16 (7.56) / 1/16 | 1/16 / 2/16 |

corr: r(L1, L3 cone) per-nibble mean -0.006 (eta=0), +0.101 (eta=1); r(L2 cone, L3 cone)
+1.000 (eta=0), +0.463 (eta=1). Whole-design scalars (eta=1 only, stored S):
corr(L1,L3) = -0.040, corr(L2,L3) = +0.0099, corr(L1,L2) = +0.038; every whole-design
scalar recovers at chance before and after any residual (L3 raw 1/16, L3|L1 1/16,
L1|L3 1/16, L2 raw 2/16, L2|L3 2/16); TVLA L3|L1 6.48 (null 3.25), L2|L1 2.67 (3.49).
**L3 recovery survives removal of L1 on PRINCE** (16/16 stays 16/16; 4/16 becomes 6/16),
as expected when the substitution cone holds no state register. Full eta sweep in the JSON.

## 2. AES emergent-glitch evidence (N=2159, whole layer, 3855 comb nets)
Baseline reproduced: CPA L1 16/16, L2 5/16, L3 15/16 (mean rank 0.06); TVLA L1 6.28.
F identical across the two annotations (0 disagreeing cells). Glitch share G/T, count
based: L2 0.540, L3 0.682 (load-weighted 0.536 / 0.654); L1 glitch-free (max 1 toggle).

| trace | bytes@0 | mean rank | max abs t (null p95) | r(hyp sum) = r(L1) |
|---|---|---|---|---|
| L3 whole | 15/16 | 0.06 | 8.87 (3.54) | +0.481 |
| L3 glitch-only (G @ c_route) | **15/16** | 0.06 | **9.02 (3.58)** | **+0.485** |
| L3 function-only (F @ c_route) | 0/16 | 90.2 | 3.34 (3.49) | +0.048 |
| L3 glitch-only given L1 | 2/16 | 69.4 | 7.68 (3.52) | 0 |
| L3 whole given L1 | 1/16 | 58.9 | 7.52 (3.50) | 0 |
| L2 glitch-only | 6/16 | 26.8 | 5.78 (3.48) | +0.186 |
| L2 glitch-only given L1 | 1/16 | 98.6 | 5.13 (3.56) | 0 |

Mean per-byte |r| at the correct key: glitch-only 0.122, function-only 0.027.
eta sweep on whole-layer L3: raw 0/11/14/14/15 at eta = 0/0.25/0.5/0.75/1; given L1
0/0/0/0/1. Verdict: on AES the routed glitch power **does recover** (15/16), because the
glitch stream is where the L1 projection lives (r=+0.485 with L1, function-only r=0.048).
"Detects but never recovers" holds only for the glitch power **after** L1 is regressed out
(7.68 > 3.52 detection, 2/16 at mean rank 69). The paper's sentence must be conditioned
on the residual.

`aes_tvla_netset_check.py`: the paper's Table I TVLA row 6.28 / 3.18 / 4.39 is reproduced
only on the 128-net PoI set (LUT outputs driving the state FFs, as in
`results_final_2026-08-03/regenerate_table.py`), where CPA is 0/16 for L2 and L3. The
whole-layer set (the one the CPA row 16/5/15 uses) gives L2 6.11 and L3 8.87. Table I
therefore mixes two net sets; its caption "whole-layer nets" is wrong for the TVLA row.

## 3. MX significance (LOG8-SUM vs LOG8-MAX)
The pair is the only one with identical decode tables (checked over all 5 formats);
the RTL differs only in `reduce_is_max` (`mx_sca_noise_silicon_2026-07-12/rtl/mx_mac_rt.sv`
lines 84-92); committed test vectors: W, activations, partial products identical in
250/250 blocks, accumulator differs in 58.

The paper's Table III numbers come from `doc/summary_mac.json` (NKEYS=32, NBLK=250,
real-SDF): LOG8-SUM median 23.15 IQR [13,31] n=30; LOG8-MAX 5.65 [3,10] n=30; ratio 4.10.
**Per-key samples of that run are not on disk** (`multikey_sweep.py` keeps them in memory).
The only per-sample data is the independent M=24 / NBLK=300 run in `work/multikey/`
(same pipeline, seed 0xC0FFEE): real-SDF per-key mean GE over live lanes, LOG8-SUM n=23
median 21.00 IQR [3.5, 27.75] vs LOG8-MAX n=24 median 5.33 IQR [2.75, 9.08]; ratio 3.94,
bootstrap 95 % CI on the median ratio [1.68, 7.00] (20 000 resamples), Mann-Whitney U=408.5,
two-sided p=0.0049. Pooled per-lane GE (51 vs 55 lanes): medians 19.0 vs 4.0, ratio 4.75
CI [2.17, 7.33], p=0.00045. Zero-delay regime: identical medians, p=0.0049. The formats
did not share secret weight sets, so no paired test.

## Provenance of the width and tau numbers
* tau = 124 ps: LUT6 IOPATH max delay `(0.1::0.124)` ns in the prjxray timing model
  `/home/dillibabu/f4pga-xc-fasm2bels/third_party/prjxray-db/artix7/timings/slicel.sdf`
  (lines 335-340), adopted as the node time-constant proxy in the AES glitch-energy note
  (`esl_crosslayer_paper_2026-07-16/planning_2026-07-30/glitch_energy_leakage_2026-07-30.tex`,
  `prince_cw305_2026-07-30/sca/alpha_curve.py` TAU=124.0, `sca/alpha_eff.py` default 124),
  cross-referenced in `evidence_models_2026-07-29/loadfactors/build_loadfactors.py` line 273.
  The annotated AES SDF itself carries no 124 ps arc (mode 123 ps); the PRINCE cell SDF is 115-157 ps.
* Stored whole-design gap census, PRINCE N=1000, 100 ps histogram bins:
  `prince_cw305_2026-07-30/build/n1000_l2.npz` contains 14,468,901 cell-delay
  gaps with median bin 3 (300 ps). `n1000_l3.npz` contains 21,705,406 route-delay
  gaps with median bin 12 (1200 ps). The earlier 400 ps cell median and the
  12,035,160 / 21,151,862 counts describe stale outputs, not these archives.
  See the review-check script and hashed log below.
* 360 / 740 ps (Table II now): PRINCE, N=100, `sca/an_glitch_audit.py` ->
  `results_n1000_2026-07-31/D_glitch_audit.txt`, 10 ps bins **censored at 1.28 ns** (128 bins).
  Censoring the N=1000 histogram at 1.28 ns gives medians 300 / 700 ps, so the two censuses
  are the same design and flow; they differ by the cap (half of the route gaps, 10.5 M of
  21.2 M, are above 1.28 ns and are dropped in the 740 ps figure).
* 600 ps (`build/alpha_eff_full.txt`, eta_eff = 0.908): the earlier N=500 cone-only campaign
  `camp_full.npz`, 64 nets, 100 ps bins.


## Review correction, 2026-10-07
The whole-design route-delay width histograms in the stored N=1000 archives
contain 21,705,406 gaps on the default placement and 19,110,942 on seed 2.
Both median bins are 12 (100 ps histogram bins, giving 1.2 ns). The default
cell-delay histogram contains 14,468,901 gaps. These whole-design gaps are
not measurements of first-substitution-cone glitch energy. The earlier
counts were stale. A reproducible check and archive hashes are in
`fableak_revision_20261007/review_resolved/evidence/check_review_numbers.py`
and `review_number_checks.json`. No simulation or capture was repeated.
