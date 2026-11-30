#!/usr/bin/env python3
# Description: paper-size heat map of the simulated average activity per layer and AES operation, 4 samples per clock cycle, last two clock cycles of AES-P1
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, contextlib, collections
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
plt.rcParams.update({"font.family": "serif", "font.size": 6.5})
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FIG = os.path.join(os.path.dirname(HERE), "figures")
with contextlib.redirect_stdout(io.StringIO()): import stage_timing_lastround as S
BASE = os.path.join(S.M, "measured_vs_model")
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys])
REG = [("state register", "State register"), ("ciphertext and other registers", "Output register"), ("key register", "Key register")]
LOG = [("SubBytes", "SubBytes"), ("ShiftRows and MixColumns", "MixColumns"), ("AddRoundKey", "AddRoundKey"), ("key schedule", "Key schedule")]
CYC = (10, 11); V = collections.defaultdict(list)                       # (layer, operation) -> traces x 2 cycles
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True)
    for o, _ in REG: V[("L1", o)].append(d["T3"][CYC, :][:, opk == o].sum(1))
    for o, _ in LOG: V[("L2", o)].append(d["T2"][CYC, :][:, opk == o].sum(1)); V[("L3", o)].append(d["T3"][CYC, :][:, opk == o].sum(1))
V = {k: np.array(v, float) for k, v in V.items()}; N = len(V[("L1", "state register")]); HD = V[("L1", "state register")][:, 1]
def share(run, o):                                                     # part of the transitions of one cycle in each 5 ns sample, from trace 0
    t = np.array([x for k, v in S.tog[run].items() if S.op(k) == o for x in v["times_ps"]]) // 5000
    return np.array([(t == i).sum() for i in range(4)], float) / max(len(t), 1)
rows = [("L1", o, n, share("route", o)) for o, n in REG] + [("L2", o, n, share("cell", o)) for o, n in LOG] + [("L3", o, n, share("route", o)) for o, n in LOG]
Z = np.array([np.concatenate([V[(l, o)][:, c].mean() * q for c in range(2)]) for l, o, n, q in rows]); R = []
for l, o, n, q in rows:
    x = V[(l, o)][:, 1]; R.append("HD" if (l, o) == ("L1", "state register") else "const." if x.std() == 0 else "%.2f" % np.corrcoef(x, HD)[0, 1])
print("N = %d" % N)
for (l, o, n, q), z, r in zip(rows, Z, R): print("%s %-16s %s  r=%s" % (l, n, " ".join("%7.1f" % x for x in z), r))
fig, (ax, ar) = plt.subplots(1, 2, figsize=(3.45, 2.45), gridspec_kw={"width_ratios": [8, 1.25], "wspace": 0.03})
im = ax.imshow(np.where(Z >= 0.5, Z, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=10, vmax=1500), extent=(44.5, 52.5, len(rows) - 0.5, -0.5)); ax.set_facecolor("0.95")
for i in range(Z.shape[0]):
    for j in range(8):
        z = Z[i, j]; ax.text(45 + j, i, "%.0f" % z if z >= 0.5 else "0", ha="center", va="center", fontsize=6 if z >= 0.5 else 5, color="white" if z > 250 else "black" if z >= 0.5 else "0.6")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([n for _, _, n, _ in rows]); ax.tick_params(length=0, pad=2)
ax.set_xticks(range(45, 53)); ax.set_xticklabels(["1", "2", "3", "4"] * 2); ax.set_xlabel("Sample within the clock cycle (simulation, 4 samples of 5 ns)", labelpad=1)
for y in (2.5, 6.5): ax.axhline(y, color="black", lw=0.7); ar.axhline(y, color="black", lw=0.7)
for x in np.arange(45.5, 52, 1): ax.axvline(x, color="white", lw=0.5)
for y in np.arange(0.5, len(rows) - 1, 1): ax.axhline(y, color="white", lw=0.5) if y not in (2.5, 6.5) else None
ax.axvline(48.5, color="black", lw=0.7)
for x, t in ((46.5, "Compute round 10"), (50.5, "Load ciphertext")): ax.text(x, -0.75, t, ha="center", va="bottom", fontsize=6.5)
for y, t in ((1, "L1\nregister bits"), (4.5, "L2 transitions\ncell delays"), (8.5, "L3 transitions\ninterconnect delays")):
    ax.text(-0.47, y, t, ha="center", va="center", rotation=90, fontsize=5.5, transform=ax.get_yaxis_transform())
ar.set_xlim(0, 1); ar.set_ylim(len(rows) - 0.5, -0.5); ar.set_xticks([]); ar.set_yticks([])
for i, r in enumerate(R): ar.text(0.5, i, r, ha="center", va="center", fontsize=6, fontweight="bold" if r[0].isdigit() and float(r) >= 0.2 else "normal")
ar.text(0.5, -0.75, "$r$ with HD", ha="center", va="bottom", fontsize=6.5)
fig.savefig(os.path.join(FIG, "rca_sample_heatmap_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
