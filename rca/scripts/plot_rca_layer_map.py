#!/usr/bin/env python3
# Description: paper figure in the terms of the paper, transitions per circuit part for L1, L2 and L3 with and without glitches, coloured by the correlation with the CPA hypothesis (simulation)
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
def cell(x, h): return (x.mean(), abs(np.corrcoef(x, h)[0, 1]) if x.std() > 0 else np.nan)
NA = (np.nan, np.nan); rows = [("State register", [cell(HD, HD), NA, NA, NA, NA])]          # columns: L1, L2 eta=0, L2 eta=1, L3 eta=0, L3 eta=1
for o, lab in (("SubBytes", "S-box logic"), ("ShiftRows and MixColumns", "MixColumns"), ("AddRoundKey", "AddRoundKey")):
    s = opk == o; rows.append((lab, [NA, cell((T2[:, s] % 2).sum(1), HD), cell(T2[:, s].sum(1), HD), cell((T3[:, s] % 2).sum(1), HD), cell(T3[:, s].sum(1), HD)]))
H = P.H; G = P.G; Z = P.Z
def pr(gs): 
    i = [G.index(g) for g in gs]; return [NA] + [cell(v, H) for v in (Z["l2"]["F"][:, i].sum(1).astype(float), Z["l2"]["X"][:, i].sum((1, 2)).astype(float), Z["l3"]["F"][:, i].sum(1).astype(float), Z["l3"]["X"][:, i].sum((1, 2)).astype(float))]
later = [g for g in G if g not in ("IW", "LS0", "LM0")]
rows += [("Input registers", [cell(Z["l3"]["REG"].sum(1).astype(float), H), NA, NA, NA, NA]), ("S-box, round 1", pr(["LS0"])), ("M-layer, round 1", pr(["LM0"])), ("Later rounds", pr(later))]
print("columns: L1 | L2 eta=0 | L2 eta=1 | L3 eta=0 | L3 eta=1   (mean transitions, |r| with the summed CPA hypothesis)")
for lab, v in rows: print("%-18s %s" % (lab, "  ".join("%8.1f (%.2f)" % x if not np.isnan(x[0]) else "       -       " for x in v)))
Mn = np.array([[x[0] for x in v] for _, v in rows]); R = np.array([[x[1] for x in v] for _, v in rows])
fig, ax = plt.subplots(figsize=(2.5, 1.85))
cm = plt.get_cmap("OrRd").copy(); cm.set_bad("0.93")
im = ax.imshow(np.ma.masked_invalid(np.where(np.isnan(Mn), np.nan, np.nan_to_num(R))), cmap=cm, vmin=0, vmax=1, aspect="auto")
for a in range(len(rows)):
    for b in range(5):
        if np.isnan(Mn[a, b]): continue
        ax.text(b, a, "%.0f" % Mn[a, b], ha="center", va="center", fontsize=6.5, color="white" if np.nan_to_num(R[a, b]) > 0.6 else "black")
ax.set_xticks(range(5)); ax.set_xticklabels(["", "$\\eta=0$", "$\\eta=1$", "$\\eta=0$", "$\\eta=1$"]); ax.xaxis.tick_top(); ax.tick_params(length=0, pad=1)
for x, t in ((0, "L1"), (1.5, "L2"), (3.5, "L3")): ax.text(x, -1.42 if x else -0.72, t, ha="center", va="bottom", fontsize=6.5)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([l for l, _ in rows])
for x in (0.5, 2.5): ax.axvline(x, color="black", lw=0.6)
for x in (1.5, 3.5): ax.axvline(x, color="white", lw=0.8)
for y in np.arange(0.5, len(rows) - 1): ax.axhline(y, color="black" if y == 3.5 else "white", lw=0.7 if y == 3.5 else 0.8)
for y, t in ((1.5, "AES"), (5.5, "PRINCE")): ax.text(-0.62, y, t, ha="center", va="center", rotation=90, fontsize=6.5, transform=ax.get_yaxis_transform())
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("$|r|$ with CPA hypothesis", fontsize=6); cb.ax.tick_params(labelsize=5.5, length=2)
fig.savefig(os.path.join(FIG, "rca_layer_map_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
