#!/usr/bin/env python3
# Description: Per-layer TVLA versus time on PRINCE, 100 ps bins
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import json, os, sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.environ.get("FABLEAK_ROOT", os.path.dirname(HERE))
PRI = os.path.join(M, "prince"); sys.path.insert(0, os.path.join(PRI, "sca"))
from common_n1000 import transition_bits, welch_all  # noqa
d3 = np.load(os.path.join(PRI, "build", "n1000_l3.npz"), allow_pickle=True); d2 = np.load(os.path.join(PRI, "build", "n1000_l2.npz"), allow_pickle=True)
assert np.array_equal(d2["pts"], d3["pts"]); d = d3
P = np.stack([d3["P"][:, 0, :], d2["P"][:, 1, :], d3["P"][:, 2, :]], 1).astype(np.float64)
pts = d3["pts"].astype(np.uint64); N, nl, nb = P.shape
B = transition_bits(pts); powbin = int(d["powbin"]); t0 = int(d["t0"]); cyc = int(d["cycle"])
print("N", N, "layers", nl, "bins", nb, "powbin ps", powbin, "t0 ps", t0, "cycle", cyc)
t = np.zeros((nl, nb))
for l in range(nl):
    for b in range(nb):
        x = P[:, l, b]
        if x.std() > 0: t[l, b] = welch_all(x, B).max()
def resid(y, x):
    X = np.column_stack([np.ones(len(y)), x]); c, *_ = np.linalg.lstsq(X, y, rcond=None); return y - X @ c
L1tot = P[:, 0, :].sum(1); tr = np.zeros(nb)
for b in range(nb):
    x = P[:, 2, b]
    if x.std() > 0: tr[b] = welch_all(resid(x, L1tot), B).max()
tt = (np.arange(nb) * powbin) / 1000.0   # ns from window start
json.dump({"t_ns": tt.tolist(), "t": t.tolist(), "N": N, "L1": t[0].tolist(), "L2": t[1].tolist(), "L3": t[2].tolist(), "L3resL1": tr.tolist()},
          open(os.path.join(HERE, "tvla_time_prince.json"), "w"))
print("L3resL1 max |t| %.2f at %.1f ns; bins above 4.5: %d" % (tr.max(), tt[tr.argmax()], int((tr > 4.5).sum())))
for l, nm in enumerate(("L1", "L2", "L3")): print(nm, "max |t| %.2f at %.1f ns; bins above 4.5: %d" % (t[l].max(), tt[t[l].argmax()], int((t[l] > 4.5).sum())))
plt.rcParams.update({"font.size": 7.5, "font.family": "serif", "mathtext.fontset": "stix", "axes.linewidth": 0.6})
fig, ax = plt.subplots(3, 1, figsize=(3.45, 2.3), sharex=True)
cols = ("#1f77b4", "#2ca02c", "#d62728")
for l, (a, nm) in enumerate(zip(ax, ("L1 registers", "L2 cells", "L3 routes"))):
    a.plot(tt, t[l], color=cols[l], lw=0.9)
    a.axhline(4.5, color="0.3", lw=0.5, ls="--"); a.set_ylabel(r"$|t|$", labelpad=1)
    a.text(0.01, 0.92, nm, transform=a.transAxes, fontsize=7, fontweight="bold", va="top")
    a.tick_params(length=2, pad=1.5, labelsize=7)
    for sp in ("top", "right"): a.spines[sp].set_visible(False)
ax[-1].set_xlabel("time in the evaluation window (ns)", labelpad=1)
fig.suptitle("Disappearing and emergent leakage on unrolled PRINCE, N=%d" % N, fontsize=7.5, y=0.995)
fig.tight_layout(pad=0.3, h_pad=0.4, rect=(0, 0, 1, 0.96))
for ext in ("pdf", "png"): fig.savefig(os.path.join(HERE, "tvla_time_prince." + ext), dpi=300)
print("wrote tvla_time_prince.pdf")
