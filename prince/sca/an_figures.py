#!/usr/bin/env python3
# Description: Figures for the N=1000 PRINCE campaign
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
RES = os.path.abspath(os.path.join(HERE, "..", "results_n1000_2026-07-31"))
sys.path.insert(0, HERE)
from common_n1000 import hyp_hw, true_key_nibbles, corr        # noqa: E402
from an_timeres import per_bin_cone, per_bin_layer             # noqa: E402

L1C, L2C, L3C = "#2C6FBB", "#7A7A7A", "#B5314C"
ETAS = [0.0, 0.25, 0.5, 0.637, 0.7, 0.85, 0.908, 1.0]
plt.rcParams.update({"font.size": 8, "axes.linewidth": 0.8,
                     "xtick.labelsize": 7, "ytick.labelsize": 7,
                     "legend.fontsize": 7, "axes.labelsize": 8})

d = {k: np.load(os.path.join(BUILD, "n1000_%s.npz" % k), allow_pickle=True)
     for k in ("l2", "l3", "full")}
pts = d["l3"]["pts"].astype(np.uint64)
N = len(pts)
H = hyp_hw(pts)
tk = true_key_nibbles()
cb = int(d["l3"]["conebin"])
pb = int(d["l3"]["powbin"])

# ---------------------------------------------------------------- fig_eta
fig, ax = plt.subplots(figsize=(3.4, 2.1))
for key, lab, col, mk in (("l2", "L2  cell annot.", L2C, "o"),
                          ("l3", "L3  routing annot.", L3C, "s"),
                          ("full", "Full  both", "black", "^")):
    T = d[key]["Tcone"].astype(np.int64)
    F = T % 2
    G = T - F
    ys = []
    for e in ETAS:
        E = (F + e * G).reshape(N, 16, 4).sum(axis=2)
        ok = 0
        for nib in range(16):
            c = np.abs(np.array([corr(E[:, nib], H[:, nib, kg]) for kg in range(16)]))
            ok += int(c[tk[nib]] > np.delete(c, tk[nib]).max())
        ys.append(ok)
    ax.plot(ETAS, ys, marker=mk, ms=3.2, lw=1.3, color=col, label=lab)
ax.axvline(0.908, ls="--", lw=0.9, color=L3C, alpha=0.8)
ax.text(0.908, 16.6, r"$\eta_{\rm eff}$=0.908", ha="center", fontsize=6.5, color=L3C)
ax.axhline(1, ls=":", lw=0.9, color="k", alpha=0.6)
ax.text(0.02, 1.4, "chance", fontsize=6.5, color="k", alpha=0.7)
ax.set_xlabel(r"glitch dissipation fraction $\eta$")
ax.set_ylabel("nibbles recovered")
ax.set_ylim(0, 18); ax.set_xlim(-0.03, 1.05)
ax.set_yticks([0, 4, 8, 12, 16])
ax.grid(alpha=0.25, lw=0.5)
ax.legend(loc="lower left", framealpha=0.95)
fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(RES, "fig_eta.pdf"))
plt.close(fig)

# ------------------------------------------------------------ fig_timeres
fig, axs = plt.subplots(3, 1, figsize=(3.6, 4.0), sharex=True)
for ax, (key, lab, col) in zip(axs, (("l2", "cell\nannotation", L2C),
                                     ("l3", "routing\nannotation", L3C),
                                     ("full", "cells +\nrouting", "black"))):
    X = d[key]["Xcone"].astype(np.int64)
    rec, rc = per_bin_cone(X, H, tk)
    act = X.sum(axis=(0, 1)).astype(float)
    t = np.arange(len(act)) * cb
    m = act > 0
    ax.bar(t[m], act[m] / act.max(), width=cb * 0.85, color=col, alpha=0.30,
           label="activity (norm.)")
    ax.plot(t[m], rc[m], lw=1.2, color=col, marker="o", ms=2.4,
            label=r"$|r|$ correct key")
    ax2 = ax.twinx()
    ax2.plot(t[m], rec[m], lw=0.9, color="k", ls="--", alpha=0.65)
    ax2.set_ylim(0, 17); ax2.set_yticks([0, 8, 16])
    ax2.set_ylabel("nibbles", fontsize=7)
    ax.set_ylabel(lab, fontsize=7.5)
    ax.set_xlim(0, 3000)
    ax.grid(alpha=0.22, lw=0.5)
    ax.legend(loc="upper right", framealpha=0.95)
axs[-1].set_xlabel("time after operand-load edge (ps)")
fig.suptitle("Round-1 cone, 50 ps bins, N=1000", fontsize=8, y=0.995)
fig.tight_layout(pad=0.3)
fig.subplots_adjust(left=0.17)
fig.savefig(os.path.join(RES, "fig_timeres.pdf"))
plt.close(fig)

# -------------------------------------------------------------- fig_power
fig, axs = plt.subplots(2, 1, figsize=(3.4, 2.9), sharex=True)
P = d["l3"]["P"].astype(np.float64)
t = np.arange(P.shape[2]) * pb / 1000.0                      # ns
for li, (lab, col) in enumerate((("L1 registers", L1C), ("L3 routing", L3C))):
    src = P[:, 0 if li == 0 else 2, :]
    mp = src.mean(axis=0)
    axs[0].plot(t, mp / max(mp.max(), 1e-12), lw=1.0, color=col, label=lab)
    rec, rc = per_bin_layer(src, H, tk)
    m = src.sum(axis=0) > 0
    axs[1].plot(t[m], rc[m], lw=1.0, color=col, label=lab)
axs[0].set_ylabel("mean power\n(normalised)", fontsize=7.5)
axs[0].legend(loc="upper right", framealpha=0.95)
axs[0].grid(alpha=0.22, lw=0.5)
axs[1].set_ylabel(r"$|r|$ correct key", fontsize=7.5)
axs[1].set_xlabel("time after operand-load edge (ns)")
axs[1].grid(alpha=0.22, lw=0.5)
axs[1].legend(loc="upper right", framealpha=0.95)
axs[1].set_xlim(0, 40)
fig.suptitle("Whole-design layer power, routing annotation, 100 ps bins",
             fontsize=7.5, y=0.995)
fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(RES, "fig_power.pdf"))
plt.close(fig)

print("wrote fig_eta.pdf, fig_timeres.pdf, fig_power.pdf to")
print("  " + RES)
