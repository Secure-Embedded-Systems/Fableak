Description: SANITY.md -- spread and degeneracy checks
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# SANITY.md -- spread and degeneracy checks

All numbers below are computed by `build_loadfactors.py` (class-level checks)
and `resolve_tokens.py` (per-token checks), against the real 5,527-net
`aes_naive_sca_L1L2L3_2026-07-27/netmap.json`. Re-run either script to
reproduce; raw correlation outputs are also saved to
`evidence/sanity_correlations.json` and `resolve_tokens_coverage.json`.

## 1. Distinct c_route values: class-level model vs. token-count

| model | distinct values (out of 5,527 nets) |
|---|---|
| old (C_WIRE=7955, C_PIP=8473) | 134 |
| corrected (C_WIRE=7536, C_PIP=8473) | 134 |
| R\*C, nonzero-class median | 134 |
| raw token count (N_wire + N_pip) | 134 |
| distinct (N_wire, N_pip) pairs | 134 |

**All four models produce exactly 134 distinct values -- the same 134,
because they are all affine rescalings of the same 134-way partition of nets
by (N_wire, N_pip).** Neither the wire-median correction nor the R\*C
substitution changes this number. This is the headline sanity result: the
2-constant class-level model has exactly as many degrees of freedom as raw
token count does, no matter which 2 constants are chosen.

## 2. Is N_wire - N_pip = 1 still near-universal?

```
frac_nets_with_Nwire_minus_Npip_eq_1 = 1.0    (5527 / 5527 nets, exactly)
corr(N_wire, N_pip) = 1.0                      (exact, to float precision)
```

**Yes -- it is now exactly universal** across all 5,527 nets in this
netmap.json (previously reported as "near-universal"; on this specific
dataset it is 100.0%, not just close). This is the structural root cause of
finding #1: since `N_pip = N_wire - 1` for every net, any linear combination
`a*N_wire + b*N_pip = (a+b)*N_wire - b` is affine in one variable by
construction, for any `a, b`.

## 3. Correlation with token count: C-only vs. R\*C

```
corr(c_fix [C-only, corrected constants], token_count)        = 1.0000000000000613
corr(c_fix, token_count)  R^2                                  = 1.0000000000001226
corr(c_rc_nonzero_median [R*C candidate], token_count)         = 0.9999999999999637
corr(c_rc_nonzero_median, token_count)  R^2                    = 0.9999999999999274
```

**Both are ~1.0 to 10+ decimal places.** Per the task's own decisive-check
framing: because this correlation is still ~1.0, **the class-level L3
upgrade (in either C-only or R\*C form) does NOT add a degree of freedom.**
The previous campaign's finding -- "L3 is occupancy-aware, not
capacitance-aware" -- **stands**, for both the corrected-constants version
and the R\*C alternative. This is reported plainly rather than as a success.

## 4. R=0 prevalence in the chipdb (why R\*C is not viable at class level)

```
wire classes with R=0:  71 / 127  (55.9%)
pip  classes with R=0: 188 / 268  (70.1%)
wire R*C median across ALL classes = 0
pip  R*C median across ALL classes = 0.0
```

Widespread `R=0` means an R\*C class-median is degenerate (zero) using the
same methodology that produced the C-only median. See PROVENANCE.md,
"R versus RC for L3", for the full argument and the physics recommendation
(keep C alone: energy `= (1/2)CV^2` does not depend on R; L3 should stay the
physically-clean layer, and the delay-only compromise belongs to L1/L2, not
L3).

## 5. Per-token resolution: does it add a degree of freedom?

```
total ROUTING tokens (5527 netmap.json nets):     187,413
resolved (named wire/PIP, prjxray-db tile tables):  77,131  (41.2%)
distinct partial per-net capacitance-aware c_route:  2,265   (vs. 134 for the class-level model)
nets fully resolved (100% of tokens):                    0 / 5,527
nets with >=1 resolved token:                        4,345 / 5,527
mean per-net token-resolution fraction (all nets):    29.3%
corr(partial resolved-token c_route, raw token count) on the 4,345 nets
  with >=1 resolved token:                            0.992857   (R^2 = 0.985765)
```

**This is a genuinely different result from the class-level check above, and
is reported honestly as such, not inflated:**

- The number of distinct values jumps from 134 (class-level, either C-only or
  R\*C) to **2,265** (per-token) -- a real, measured increase in resolution.
  Per-token resolution is not vacuous.
- BUT correlation with raw token count is **0.9929 (R²=0.986)** -- lower
  than the class-level model's ~1.0, so *some* new, capacitance-driven
  variation has entered the result, but the majority of the signal (~98.6%
  of variance) is still explained by token count alone. **This falls short
  of decisively refuting "L3 is mostly occupancy-aware"** -- it shows a
  measurable but modest capacitance-driven residual on top of the dominant
  occupancy signal.
- Because 0 of 5,527 nets are fully resolved (the SITEWIRE site-internal gap,
  see PROVENANCE.md 3c), this partial-sum correlation is computed on
  incomplete per-net totals and should be read as suggestive, not as a
  clean replacement metric for the full-coverage case.

## 6. Bottom-line honesty check (per the task's explicit instruction)

The task asked: *"do not report the upgrade as a success if the numbers say
it changes nothing."*

- **Class-level (2-constant) L3, C-only vs. R\*C: reported as NO CHANGE.**
  Both give R²≈1.0 with token count and exactly 134 distinct values,
  identical to the old model's degeneracy. The wire-constant correction
  (7955->7536) and the R\*C question are both resolved honestly as "does not
  fix the degeneracy" -- worth doing for correctness of the constants
  themselves, but not a capacitance-awareness upgrade.
- **Per-token L3: reported as a PARTIAL, NOT decisive change.** Coverage is
  41.2% of tokens / 0% of nets fully resolved / R² drops from ~1.0 to 0.986.
  This is real movement, not nothing, but it does not amount to "L3 is now
  capacitance-aware" -- it amounts to "L3 has a documented, partially
  resolvable capacitance-aware residual on top of a still-dominant
  occupancy signal, blocked from full resolution by the absence of a
  SLICE site-internal wiring model on this machine."
