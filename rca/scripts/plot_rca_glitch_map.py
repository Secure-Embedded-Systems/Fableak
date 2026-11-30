#!/usr/bin/env python3
# Description: paper figure, functional transitions and glitches per operation for AES-P1 and PRINCE-P1 with their correlation to the summed CPA hypothesis (simulation)
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 6.5})
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FIG = os.path.join(os.path.dirname(HERE), "figures")
with contextlib.redirect_stdout(io.StringIO()):
    import stage_timing_lastround as S
    import prince_ops_analysis as P
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys]); T2 = []; T3 = []
for f in sorted(glob.glob(os.path.join(S.M, "measured_vs_model/data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); T2.append(d["T2"][11].astype(np.int16)); T3.append(d["T3"][11].astype(np.int16))
T2 = np.array(T2, float); T3 = np.array(T3, float); HD = T3[:, opk == "state register"].sum(1)
cor = lambda x, h: np.corrcoef(x, h)[0, 1] if x.std() > 0 else np.nan
rows = []
for o, lab in (("SubBytes", "S-box logic"), ("ShiftRows and MixColumns", "MixColumns"), ("AddRoundKey", "AddRoundKey")):
    s = opk == o; F = (T3[:, s] % 2).sum(1); G2 = T2[:, s].sum(1) - (T2[:, s] % 2).sum(1); G3 = T3[:, s].sum(1) - F
    rows.append((lab, [(x.mean(), cor(x, HD)) for x in (F, G2, G3)]))
for g, lab in (("LS0", "S-box, round 1"), ("LM0", "M-layer, round 1")):
    i = P.G.index(g); F = P.Z["l3"]["F"][:, i].astype(float); G2 = P.Z["l2"]["X"][:, i].sum(1) - P.Z["l2"]["F"][:, i]; G3 = P.Z["l3"]["X"][:, i].sum(1) - F
    rows.append((lab, [(x.mean(), cor(x.astype(float), P.H)) for x in (F, G2, G3)]))
print("AES N = %d, PRINCE N = %d" % (len(HD), len(P.H)))
for lab, v in rows: print("%-18s %s" % (lab, "  ".join("%7.1f (r=%+.2f)" % x for x in v)))
R = np.array([[x[1] for x in v] for _, v in rows]); Mn = np.array([[x[0] for x in v] for _, v in rows])
fig, ax = plt.subplots(figsize=(3.3, 1.55))
im = ax.imshow(np.nan_to_num(R), cmap="RdBu_r", vmin=-0.8, vmax=0.8, aspect="auto")
for a in range(5):
    for b in range(3):
        t = "0" if Mn[a, b] < 0.05 else "%.0f  ($r$ = %.2f)" % (Mn[a, b], R[a, b]); ax.text(b, a, t, ha="center", va="center", fontsize=6.3, color="white" if abs(np.nan_to_num(R[a, b])) > 0.5 else "black")
ax.set_xticks(range(3)); ax.set_xticklabels(["Functional\ntransitions", "Glitches,\ncell delays", "Glitches,\ninterconnect delays"]); ax.xaxis.tick_top(); ax.tick_params(length=0, pad=1)
ax.set_yticks(range(5)); ax.set_yticklabels([l for l, _ in rows])
for x in (0.5, 1.5): ax.axvline(x, color="white", lw=1)
for y in (0.5, 1.5, 3.5): ax.axhline(y, color="white", lw=1)
ax.axhline(2.5, color="black", lw=0.7)
for y, t in ((1, "AES"), (3.5, "PRINCE")): ax.text(-0.52, y, t, ha="center", va="center", rotation=90, fontsize=6.5, transform=ax.get_yaxis_transform())
cb = fig.colorbar(im, ax=ax, fraction=0.045, pad=0.02); cb.set_label("$r$ with hypothesis", fontsize=6); cb.ax.tick_params(labelsize=5.5, length=2)
fig.savefig(os.path.join(FIG, "rca_glitch_map_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
