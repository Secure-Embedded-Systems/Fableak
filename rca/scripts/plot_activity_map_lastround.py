#!/usr/bin/env python3
# Description: simulated average number of register-bit toggles and transitions per AES operation, binned at 4 samples per clock cycle, around the final round of AES-P1
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, json, os, re, sys, collections
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
plt.rcParams.update({"font.family": "serif", "font.size": 8})
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "measured_vs_model"); FIG = os.path.join(os.path.dirname(HERE), "figures"); RES = os.path.join(os.path.dirname(HERE), "results")
ARG = [int(x) for x in sys.argv[1:3]]; sys.argv = sys.argv[:1]; import io, contextlib            # optional: first and last sample
with contextlib.redirect_stdout(io.StringIO()): import stage_timing_lastround as S          # net -> operation, toggle times of trace 0
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys])
REG = ["state register", "key register", "ciphertext and other registers"]; LOG = ["SubBytes", "ShiftRows and MixColumns", "AddRoundKey", "key schedule"]
A2 = collections.defaultdict(float); A3 = collections.defaultdict(float); G3 = collections.defaultdict(float); G2 = collections.defaultdict(float); N = 0
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); T2 = d["T2"]; T3 = d["T3"]; N += 1
    for o in REG + LOG:
        m = opk == o; A2[o] = A2[o] + (T2[:, m] > 0).sum(1); A3[o] = A3[o] + (T3[:, m] > 0).sum(1); G3[o] = G3[o] + T3[:, m].sum(1); G2[o] = G2[o] + T2[:, m].sum(1)
for D in (A2, A3, G3, G2):
    for o in D: D[o] = D[o] / N                                        # mean per clock cycle, 12 cycles
def quarter(run, o, count_nets):                                       # share of one cycle that falls in each 5 ns sample, from trace 0 in the final-round cycle
    T = collections.defaultdict(list)
    for k, v in S.tog[run].items():
        if S.op(k) == o: T[k] = np.array(v["times_ps"]) // 5000
    if count_nets: q = np.array([sum(1 for t in T.values() if (t == i).any()) for i in range(4)], float); return q / max(len(T), 1)
    q = np.array([sum(int((t == i).sum()) for t in T.values()) for i in range(4)], float); return q / max(q.sum(), 1)
rows = [("register bits", o, A3[o], quarter("route", o, True)) for o in REG]
rows += [("transitions (cell delays)", o, G2[o], quarter("cell", o, False)) for o in LOG]
rows += [("transitions (interconnect delays)", o, G3[o], quarter("route", o, False)) for o in LOG]
s0, s1 = ARG if len(ARG) == 2 else (40, 60); Z = np.zeros((len(rows), s1 - s0 + 1))
for i, (_, o, a, q) in enumerate(rows):
    for c in range(12):
        for j in range(4):
            s = 4 * c + 5 + j                                          # model cycle c follows measured samples 4c+5 to 4c+8
            if s0 <= s <= s1: Z[i, s - s0] = a[c] * q[j]
print("N=%d traces" % N)
for (g, o, a, q), z in zip(rows, Z): print("%-34s %-30s cycles 9,10,11: %6.1f %6.1f %6.1f  sample shares %s" % (g, o, a[9], a[10], a[11], np.round(q, 2)))
WIDE = s1 - s0 > 10; FS = 5 if WIDE else 7
fig, ax = plt.subplots(figsize=(7.2 if WIDE else 5.6, 3.5))
im = ax.imshow(np.where(Z > 0, Z, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=1, vmax=2000), extent=(s0 - 0.5, s1 + 0.5, len(rows) - 0.5, -0.5))
for i in range(Z.shape[0]):
    for j in range(Z.shape[1]):
        ax.text(s0 + j, i, "%.0f" % Z[i, j] if Z[i, j] >= 0.5 else "0", ha="center", va="center", fontsize=FS, color="white" if Z[i, j] > 300 else "black")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([o for _, o, _, _ in rows], fontsize=6.5)
b = 0
for g in ("register bits", "transitions (cell delays)", "transitions (interconnect delays)"):
    n = sum(1 for r in rows if r[0] == g); ax.axhline(b + n - 0.5, color="black", lw=0.6)
    ax.text(s1 + 0.7, b + (n - 1) / 2.0, g.replace(" (", "\n("), ha="left", va="center", fontsize=6.5); b += n
for c in range(8, 13):
    if s0 < 4 * c + 8.5 < s1: ax.axvline(4 * c + 8.5, color="0.3", lw=0.6, ls=":")
OPS = {8: "", 9: "load round 8 result\ncompute round 9", 10: "load round 9 result\ncompute round 10", 11: "load ciphertext\n(logic result unused)", 12: "idle"}
for c, t in OPS.items():
    lo, hi = max(4 * c + 5, s0), min(4 * c + 8, s1)
    if lo <= hi and t: ax.text((lo + hi) / 2.0, -0.7, t, ha="center", va="bottom", fontsize=4.8 if WIDE else 6.5)
ax.set_xlim(s0 - 0.5, s1 + 0.5); ax.set_xticks(range(s0, s1 + 1, 2 if WIDE else 1)); ax.set_xlabel("sample (simulation binned at 4 samples of 5 ns per clock cycle, numbered as in the measured trace)")
cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.26); cb.set_label("average count per sample (N = %d)" % N)
fig.savefig(os.path.join(FIG, "activity_map_lastround_2026-11-15.pdf" if WIDE else "activity_map_lastround_s%d_s%d_2026-11-15.pdf" % (s0, s1)), bbox_inches="tight")
