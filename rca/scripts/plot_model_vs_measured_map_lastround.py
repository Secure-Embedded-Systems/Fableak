#!/usr/bin/env python3
# Description: zoom of the correlation map on the final AES round, estimated power per clock cycle (rows) against measured CW305 samples (columns)
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 8})
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27"); sys.path.insert(0, os.path.join(AES, "sca"))
from analyze_layers import weights
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "measured_vs_model"); FIG = os.path.join(os.path.dirname(HERE), "figures"); RES = os.path.join(os.path.dirname(HERE), "results")
w = weights(os.path.join(AES, "netmap.json"))
meas = np.load(os.path.join(M, "silicon/openflow/openflow_cpa_5000.npz"))
ids, V = [], {"L1": [], "L2": [], "L3": []}
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); ids.append(int(os.path.basename(f)[1:6])); T2 = d["T2"].astype(np.float64); T3 = d["T3"].astype(np.float64)
    V["L1"].append(T3 @ w["l1_state"]); V["L2"].append(T2 @ w["l2"]); V["L3"].append(T3 @ w["l3"])
ids = np.array(ids); Y = meas["traces"][ids].astype(float); N = len(ids); Yc = Y - Y.mean(0); Yn = np.linalg.norm(Yc, axis=0)
TH = 4.5 / np.sqrt(N); R = {}
for k in V:
    X = np.array(V[k]); Xc = X - X.mean(0); Xn = np.linalg.norm(Xc, axis=0); Xn[Xn == 0] = 1
    R[k] = (Xc.T @ Yc) / (Xn[:, None] * Yn[None, :])                 # cycles x samples
C = R["L1"].shape[0]; cf = C - 1; sf = int(np.abs(R["L1"][cf]).argmax())             # final round is the last model cycle
c0, c1 = max(0, cf - 3), min(C - 1, cf + 1); s0, s1 = max(0, sf - 10), min(63, sf + 10)
print("N=%d cycles=%d threshold=%.3f final-round row=%d zoom rows %d-%d samples %d-%d" % (N, C, TH, cf, c0, c1, s0, s1))
A0, A1 = 48, 56                                                     # samples with every value shown
fig, ax = plt.subplots(3, 1, figsize=(7.2, 4.6), sharex=True)
for a, k in zip(ax, ("L1", "L2", "L3")):
    Z = R[k][c0:c1 + 1, s0:s1 + 1]
    im = a.imshow(Z, aspect="auto", cmap="RdBu_r", vmin=-0.55, vmax=0.55, origin="lower", extent=(s0 - 0.5, s1 + 0.5, c0 - 0.5, c1 + 0.5))
    for i in range(Z.shape[0]):
        for j in range(Z.shape[1]):
            if abs(Z[i, j]) > TH or A0 <= s0 + j <= A1: a.text(s0 + j, c0 + i, "%.2f" % Z[i, j], ha="center", va="center", fontsize=5, color="white" if abs(Z[i, j]) > 0.3 else "black")
    a.add_patch(plt.Rectangle((A0 - 0.5, c0 - 0.5), A1 - A0 + 1, c1 - c0 + 1, fill=False, ec="black", lw=0.8))
    a.set_yticks(range(c0, c1 + 1)); a.set_yticklabels(["%d%s" % (c, " (final)" if c == cf else "") for c in range(c0, c1 + 1)]); a.set_ylabel("%s estimate\nclock cycle" % k)
    c, s = np.unravel_index(np.abs(Z).argmax(), Z.shape); print("%s: strongest r %.3f at model cycle %d, measured sample %d" % (k, Z[c, s], c0 + c, s0 + s))
    print("   samples above threshold in row %d: %s" % (cf, [s0 + j for j in range(Z.shape[1]) if abs(R[k][cf, s0 + j]) > TH]))
ax[2].set_xticks(range(s0, s1 + 1, 2)); ax[2].set_xlabel("measured sample (4 per clock cycle)")
OPS = {8: "", 9: "load round 8 result\ncompute round 9", 10: "load round 9 result\ncompute round 10", 11: "load ciphertext\n(logic result unused)", 12: "idle"}
for c, t in OPS.items():                                              # model cycle c follows measured samples 4c+5 to 4c+8
    lo, hi = max(4 * c + 5, s0), min(4 * c + 8, s1)
    if lo > hi or not t: continue
    ax[0].annotate("", xy=(lo - 0.4, c1 + 0.75), xytext=(hi + 0.4, c1 + 0.75), arrowprops=dict(arrowstyle="|-|", lw=0.6, mutation_scale=2), annotation_clip=False)
    ax[0].text((lo + hi) / 2.0, c1 + 0.95, t if hi - lo >= 2 else t.split("\n")[0], ha="center", va="bottom", fontsize=6, clip_on=False)
for a in ax:
    for c in range(8, 13): a.axvline(4 * c + 8.5, color="0.4", lw=0.4, ls=":")
fig.tight_layout(); cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02); cb.set_label("correlation r (shown for samples 48 to 56 and where |r| > 4.5/$\\sqrt{N}$)")
fig.savefig(os.path.join(FIG, "model_vs_measured_map_lastround_2026-11-15.pdf"), bbox_inches="tight")
