#!/usr/bin/env python3
# Description: PRINCE-P1 simulated activity heat maps, per layer and operation in 4 samples per clock cycle, and per stage in 1 ns bins
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
plt.rcParams.update({"font.family": "serif", "font.size": 6.5})
import prince_ops_analysis as A
FIG = os.path.join(os.path.dirname(A.HERE), "figures"); Z, G, H = A.Z, A.G, A.H; N = len(H)
ROWS = [("Whitening in", ["IW"]), ("S-box, round 1", ["LS0"]), ("M-layer, key, round 1", ["LM0", "LA0"]), ("Rounds 2 to 5", A.ROWS[3][1]), ("Rounds 6 and 7", ["MS", "MM", "MI"]), ("Rounds 8 to 12", A.ROWS[5][1]), ("Whitening out", ["FW"])]
def series(run, gs):                                                   # traces x 84 bins of 1 ns
    if gs == "reg": return Z[run]["REG"].astype(float)
    if gs == "other": return Z[run]["OTHER"].astype(float)
    return Z[run]["X"][:, [G.index(g) for g in gs]].sum(1).astype(float)
rows = [("L1", "Registers", "l3", "reg")] + [("L2", n, "l2", gs) for n, gs in ROWS] + [("L2", "Logic outside PRINCE", "l2", "other")] + [("L3", n, "l3", gs) for n, gs in ROWS] + [("L3", "Logic outside PRINCE", "l3", "other")]
Zm = []; R = []
for l, n, run, gs in rows:
    T = series(run, gs); Zm.append(T.mean(0).reshape(4, 21).sum(1)); t = T.sum(1); R.append("const." if t.std() == 0 else "%.2f" % np.corrcoef(t, H)[0, 1])
Zm = np.array(Zm); print("N = %d, 4 samples of 21 ns per 84 ns clock cycle" % N)
for (l, n, run, gs), z, r in zip(rows, Zm, R): print("%s %-24s %s  r=%s" % (l, n, " ".join("%8.1f" % x for x in z), r))
fig, (ax, ar) = plt.subplots(1, 2, figsize=(3.45, 3.3), gridspec_kw={"width_ratios": [4, 1.0], "wspace": 0.03})
ax.imshow(np.where(Zm >= 0.5, Zm, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=10, vmax=12000), extent=(0.5, 4.5, len(rows) - 0.5, -0.5)); ax.set_facecolor("0.95")
for i in range(len(rows)):
    for j in range(4):
        z = Zm[i, j]; ax.text(1 + j, i, "%.0f" % z if z >= 0.5 else "0", ha="center", va="center", fontsize=6 if z >= 0.5 else 5, color="white" if z > 1500 else "black" if z >= 0.5 else "0.6")
ax.set_yticks(range(len(rows))); ax.set_yticklabels([n for _, n, _, _ in rows]); ax.tick_params(length=0, pad=2)
ax.set_xticks(range(1, 5)); ax.set_xlabel("Sample within the clock cycle\n(simulation, 4 samples of 21 ns)", labelpad=1)
for y in np.arange(0.5, len(rows) - 1, 1): ax.axhline(y, color="black" if y in (0.5, 8.5) else "white", lw=0.7 if y in (0.5, 8.5) else 0.5)
for y in (0.5, 8.5): ar.axhline(y, color="black", lw=0.7)
for x in (1.5, 2.5, 3.5): ax.axvline(x, color="white", lw=0.5)
for y, t in ((0, "L1"), (4.5, "L2 transitions\ncell delays"), (12.5, "L3 transitions\ninterconnect delays")): ax.text(-0.95, y, t, ha="center", va="center", rotation=90, fontsize=5.5, transform=ax.get_yaxis_transform())
ax.text(2.5, -0.75, "One clock cycle (all rounds)", ha="center", va="bottom", fontsize=6.5)
ar.set_xlim(0, 1); ar.set_ylim(len(rows) - 0.5, -0.5); ar.set_xticks([]); ar.set_yticks([])
for i, r in enumerate(R): ar.text(0.5, i, r, ha="center", va="center", fontsize=6, fontweight="bold" if r[0] in "0123456789-" and abs(float(r)) >= 0.2 else "normal")
ar.text(0.5, -0.75, "$r$ with hyp.", ha="center", va="bottom", fontsize=6.5)
fig.savefig(os.path.join(FIG, "rca_prince_sample_heatmap_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
# stage against time, 1 ns bins
fig, ax = plt.subplots(1, 2, figsize=(3.45, 3.4), sharey=True, gridspec_kw={"width_ratios": [8, 34], "wspace": 0.04})
for a, run, tmax, lab in ((ax[0], "l2", 8, "Cell delays"), (ax[1], "l3", 34, "Interconnect delays")):
    Mx = Z[run]["X"].mean(0)[:, :tmax]
    im = a.imshow(np.where(Mx >= 0.05, Mx, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=1, vmax=500), extent=(0, tmax, len(G) - 0.5, -0.5)); a.set_facecolor("0.95")
    a.set_title(lab, fontsize=6.5, pad=2); a.set_xticks([0, 4] if tmax < 10 else [0, 10, 20, 30]); a.tick_params(length=2, pad=1)
    a.axvline(21, color="black", lw=0.5, ls=":") if tmax > 21 else None
ax[0].set_yticks(range(len(G))); ax[0].set_yticklabels(G, fontsize=4.5); ax[0].set_ylabel("PRINCE stage, input to output", labelpad=1)
fig.text(0.5, 0.03, "Time after the clock edge (ns), simulation", ha="center", fontsize=6.5)
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("mean transitions per ns", fontsize=6); cb.ax.tick_params(labelsize=5.5)
fig.savefig(os.path.join(FIG, "rca_prince_stage_time_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
