Description: PRINCE CW305 — N=1000 simulated SCA campaign
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# PRINCE CW305 — N=1000 simulated SCA campaign

Date: 2026-07-31
Vehicle: fully unrolled PRINCE-64/128, `xc7a35tftg256-2` (CW305, Artix-7 A35T)
Attack: round-1, recovers `k0 ^ k1` over 16 nibbles of 16 hypotheses. Chance = 1/16.

Everything below comes from **one simulation pass per trace**. Running the
detection test, the recovery attack and the time-resolved attack as three
campaigns would have cost three times the simulation and put each product on a
different set of plaintexts, so no product could be compared against another.

## 1. What was run

| Script | Product |
|---|---|
| `sca/campaign_n1000.py` | 3 annotations × 1000 traces; scalars, cone counts, cone time-bins, per-layer power traces |
| `sca/an_tvla.py` | A — leakage detection per layer, 1000-permutation null |
| `sca/an_cpa.py` | B — CPA, η sweep on the cone + whole-design layer scalars |
| `sca/an_timeres.py` | C — time-resolved CPA inside the clock cycle |
| `sca/an_glitch_audit.py` | D — glitch content of each annotation, by scope |
| `sca/an_sdf_audit.py` | E — the delay populations each annotation supplies |
| `sca/an_figures.py` | `fig_eta.pdf`, `fig_timeres.pdf`, `fig_power.pdf` |

Cost: 3000 simulations, ~5 min per annotation on 12 cores. Each VCD (14 MB) is
deleted before the next trace, so the campaign never stores more than one.

### Time axis

Every product is windowed to the single `crypt_clk` cycle in which the unrolled
cloud evaluates: **[3066000, 3150000) ps**. T0 is the operand-load edge, found
as a register transition at 3066000 ps that is *identical under all three
annotations* (`sca/probe_edge.py`). Anchoring on the cone instead would give
each annotation its own origin, because the cone's first event sits one
annotation-dependent propagation delay after the edge (L3 +150 ps, L2 +238 ps,
Full +389 ps), and the three power traces would not be superimposable.

98.7 % of combinational activity falls within 42 ns of the edge; 0.3 % precedes it.

### Validation before any inference

`campaign_n1000.py` reproduces the established `run_campaign.py` **exactly** —
`Tcone` identical on 24 traces at the same seed. Mean L1 is 197.10 under all
three annotations, as Eq. (5) requires: a register cannot glitch, so L1 must be
annotation-independent.

## 2. A — Leakage detection (N=1000, 64 transition-bit partitions, 1000 permutations)

| Layer | max \|t\| | null p95 | verdict |
|---|---|---|---|
| L1 registers | **7.87** | 3.35 | leaks |
| L2 cells (cell annot.) | 2.62 | 3.36 | no detection |
| L3 routing (routing annot.) | **6.64** | 3.37 | leaks |
| L3 (both annot.) | **6.72** | 3.36 | leaks |
| L2 after L1 regressed out | 2.67 | 3.33 | no detection |
| L3 after L1 regressed out | **6.48** | 3.34 | leaks |

L1 explains 0.2 % of L3's variance (r = −0.040), so L3 is not a restatement of
the register layer. **This is the opposite of the AES outcome and it survives at
N=1000.**

### The L1 number changed, and the reason is windowing

The letter reports L1 = 3.59 for PRINCE. That figure was computed over the whole
2.4 µs dump, which includes USB-domain registers toggling long after the cipher
has settled. Windowed to the evaluation cycle, the same 1000 plaintexts give
**L1 = 7.87** (mean drops 468.7 → 197.1 as the out-of-window activity is
removed). L2 and L3 are unchanged by the windowing (2.62 and 6.64 either way),
because all combinational activity already sits inside the cycle.

The old number is diluted, not wrong-by-bug — but the letter's sentence "L1
clears its null by a quarter of a unit" no longer holds. See §6.

## 3. B — Recovery (CPA)

### B1. Round-1 cone, E = F + η·G, nibbles of 16

| Annotation | η=0 | 0.25 | 0.5 | 0.637 | 0.7 | 0.85 | 0.908 | 1.0 |
|---|---|---|---|---|---|---|---|---|
| L2 cell | 16 | 16 | 16 | 16 | 16 | 16 | 16 | 16 |
| L3 routing | 16 | 16 | 12 | 8 | 7 | 6 | **6** | 4 |
| Full | 16 | 16 | 12 | 7 | 6 | 5 | **5** | 3 |

Reproduces the letter exactly at η ∈ {0, 0.5, 1}: L3 16/12/4, Full 16/12/3.
At the measured η_eff = 0.908, L3 returns 6/16 and Full 5/16.

Activity decomposition of the cone: L3 T/F = 2.090, G/T = 0.522, r(T,HW) = +0.463
(letter: 2.073, 0.518, +0.457). Full: 2.028, 0.507, +0.439 (letter: 2.014, 0.504,
+0.432).

### B2. Whole-design layer scalar — the same quantity the detection test scored

| Layer | nibbles | mean \|r\| true key | permutation null |
|---|---|---|---|
| L1 registers | 1/16 | 0.094 | 1.03 (p95 = 3) |
| L2 cells | 2/16 | 0.031 | 1.18 (p95 = 3) |
| L3 routing | 1/16 | 0.037 | 0.97 (p95 = 3) |
| L3 full | 0/16 | 0.034 | 1.01 (p95 = 2) |

**No layer recovers a key from the whole-design scalar — every result is at
chance.** In particular L1 detects at |t| = 7.87 and recovers 1/16, which is
exactly chance. Detection and recovery are different questions, and on this
vehicle the register layer answers only the first. The L1 detection is the
host-boundary operand register leaking the *plaintext*, which the attacker
already knows.

## 4. C — Time-resolved CPA inside one clock cycle

### C1. Round-1 cone, 50 ps bins

| Annotation | occupied bins | span | best single bin | all bins summed |
|---|---|---|---|---|
| cell | 3 | 200–300 ps | **9/16** at 250 ps | 16/16 |
| routing | 38 | 150–2550 ps | 1/16 | 4/16 |
| cells + routing | 44 | 350–2850 ps | 1/16 | 3/16 |

Under cell timing the cone settles inside three 50 ps bins and one of them alone
returns 9 nibbles. Under routing timing the same transitions are smeared over
2.4 ns and **no single bin returns more than one nibble** — time resolution
localises the leak without exploiting it. This confirms the letter's claim at
N=1000 (it was stated at N=300).

### C2. Whole-design per-layer power trace, 100 ps bins, 840 bins per cycle

The simulated equivalent of a measured trace: every net contributes to every
sample, weighted by its layer's load factor, and the attacker sees only the sum.

| Annotation | Layer | occupied bins | peak \|r\| | best bin |
|---|---|---|---|---|
| cell | L1 | 5 | 0.094 | 1/16 |
| cell | L2 = L3 | 58 | 0.203 | **14/16** at 200 ps |
| routing | L1 | 5 | 0.094 | 1/16 |
| routing | L2 = L3 | 314 | 0.117 | 4/16 |
| full | L1 | 5 | 0.094 | 1/16 |
| full | L2 = L3 | 364 | 0.101 | 5/16 |

A single 100 ps sample of the *whole design* under cell timing recovers 14 of 16
nibbles, while the untimed scalar over the same nets recovers 2. Time resolution
is worth more than any load-factor choice. Under routing timing the same
resolution buys only 4/16, because routing spreads the cone's contribution
across 314 bins where the rest of the design drowns it.

### C3. Leakage decays through the cycle

Whole-design L3 power: r(bin |r|, bin time) = **−0.538**; mean |r| = 0.048 before
7 ns against 0.026 after 18 ns.

On the cone, which is the scope the letter reported: r(|r|, time) = **−0.472**,
r(|r|, activity) = **+0.720**, mean |r| = 0.103 before 700 ps against 0.031 after
1800 ps. The letter's figures at N=300 were −0.382, +0.641, 0.082, 0.034 — same
structure, sharper at N=1000.

### C4. L2 and L3 are not separable by load factor on this vehicle

r(P_L2, P_L3) = **+1.000000** under every annotation, and the global L3/L2 ratio
is exactly 7536.000000 = C_route/C_LUT. Of 9743 combinational nets, 9699 carry
the LUT factor 1.0 and 44 the carry factor 2.9251 — and **no carry-chain net
toggles inside the evaluation window**, so the two weightings are exactly
proportional and correlation is scale-invariant. Only the *delay annotation*
separates L2 from L3 here. This is consistent with the letter's framing, and it
is worth stating outright.

## 5. D and E — Do L2 and L3 actually contain glitches?

**Yes for both — but not on the cone under cell timing.** (N=100 traces.)

| Annotation | Scope | nets | % with T>1 | T/F | G/T |
|---|---|---|---|---|---|
| cell | cone, depth 2 | 64 | **0.0 %** | 1.000 | **0.000** |
| cell | deep, to depth 35 | 9679 | 85.5 % | 9.917 | 0.899 |
| cell | whole design | 9743 | 84.7 % | 9.764 | 0.898 |
| routing | cone | 64 | 37.6 % | 2.101 | 0.524 |
| routing | deep | 9679 | 90.4 % | 14.282 | 0.930 |
| routing | whole design | 9743 | 89.7 % | 14.073 | 0.929 |
| full | whole design | 9743 | 90.7 % | 15.472 | 0.935 |

Reproduces the letter's depth table (cell 81.7 % / G/T 0.892; routing 86.8 % /
0.926) within sampling.

**The flat L2 row in B1 is therefore a property of the target, not of the
layer.** L2 carries glitches on 84.7 % of its switching nets; the round-1 cone
simply sits two levels behind the register, where quantised cell delay opens no
glitch window. Reading that flat row as "L2 is robust to η" would be wrong.

Measured gap widths: cell median 360 ps (quartiles 160/480), routing median
740 ps (400/1000). Both are well above the ~124 ps inertial threshold, so these
are energy-carrying glitches, not sub-gate artifacts — which is what makes η
bounded away from zero.

### E. The delay populations behind those glitches

| Annotation | arcs | distinct values | range |
|---|---|---|---|
| IOPATH (cell) | 15 672 | **14** | 115–157 ps |
| INTERCONNECT (routing) | 15 197 | **1 100** | 0–3 730 ps |

Cell values in full: 115, 116, 118, 119, 123, 145, 148, 149, 150, 151, 152, 153,
156, 157 ps. Most frequent 123 ps (57.6 % of arcs). Routing: median 764 ps,
6.4 % of arcs at zero delay.

Cell delay offers 42 ps of spread across 14 values; routing offers 3730 ps
across 1100 — roughly **89× the arrival skew**. That is the mechanism behind the
depth result: routing opens a glitch window at depth 2, cell delay needs ~35
levels to accumulate one.

Table I of the letter is confirmed on every entry except one: it gives the cell
range as 116–153 ps, and the SDF actually carries 115–157 ps. The count (14) and
the mode (123 ps) are right.

## 6. Changes the letter needs

1. **PRINCE L1 detection.** 3.59 → **7.87** (null 3.35) once the statistic is
   windowed to the evaluation cycle. The sentence "L1 clears its null by a
   quarter of a unit" must go. The conclusion it supported — that L3 is a
   channel of its own — is *unaffected*, and in fact is now better supported:
   L3 survives regression at 6.48 and L1 explains 0.2 % of its variance.
2. **Add the detection/recovery split.** L1 detects at 7.87 and recovers 1/16 =
   chance (§B2). This is the cleanest statement of the letter's own thesis and
   it is currently missing.
3. **Cell delay range** in Table I: 116–153 ps → 115–157 ps.
4. **Qualify the flat L2 η row.** It reflects a glitch-free depth-2 target, not
   a glitch-free layer; L2 glitches on 84.7 % of switching nets design-wide.
5. **Optional, and strong:** C2's result that one 100 ps sample of the whole
   design recovers 14/16 nibbles under cell timing, against 2/16 for the untimed
   scalar over the same nets.
