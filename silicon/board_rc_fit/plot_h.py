#!/usr/bin/env python3
# Description: fitted board response h (register estimate as input) against time after the clock edge, for 16, 32 and 64 samples per cycle, free fit and negative-only RC
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 7.6, "font.weight": "bold", "axes.labelweight": "bold", "axes.linewidth": 0.9, "xtick.major.width": 0.9, "ytick.major.width": 0.9})
HERE = os.path.dirname(os.path.abspath(__file__)); TS = 1e3 / 96                                  # ns per sample at 96 MS/s
COL = {16: "#0072B2", 32: "#009E73", 64: "#D55E00"}
fig, axs = plt.subplots(2, 1, figsize=(3.45, 2.9), sharex=True, gridspec_kw={"hspace": 0.12, "left": 0.14, "right": 0.985, "top": 0.98, "bottom": 0.13})
for spc in (16, 32, 64):
    d = np.load(os.path.join(HERE, "h_%dspc_L1.npz" % spc)); t = d["lags"] * TS; k = max(1, spc // 16)
    hf = np.convolve(d["h_fir"], np.ones(k) / k, "same"); s = -hf.min()
    axs[0].plot(t, hf / s, color=COL[spc], lw=1.0, label="%d per cycle (%.0f ns clock)" % (spc, spc * TS))
    axs[1].plot(t, d["h_rc1"] / -d["h_rc1"].min(), color=COL[spc], lw=1.0)
for a, lab in zip(axs, ("free fit", "negative-only RC")):
    a.axhline(0, color="0.6", lw=0.4); a.axvline(100, color="0.3", lw=0.7, ls="--"); a.set_ylim(-1.15, 0.75); a.set_yticks([-1, 0, 0.4]); a.set_ylabel("h (norm.)", labelpad=0)
    a.text(0.99, 0.06, lab, transform=a.transAxes, ha="right", va="bottom", fontsize=6.8)
    a.spines["top"].set_visible(False); a.spines["right"].set_visible(False); a.tick_params(length=2, pad=1)
axs[0].legend(frameon=False, fontsize=6, loc="upper right", handlelength=1.2, labelspacing=0.1); axs[0].text(104, -1.05, "100 ns", fontsize=6)
axs[1].set_xlim(-40, 450); axs[1].set_xlabel("time after the clock edge (ns)", labelpad=1)
for e in ("pdf", "png"): fig.savefig(os.path.join(HERE, "board_response." + e), bbox_inches="tight", pad_inches=0.01, dpi=300)
