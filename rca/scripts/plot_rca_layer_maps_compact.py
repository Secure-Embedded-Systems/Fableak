#!/usr/bin/env python3
# Description: paper figures, one per cipher, transitions per circuit part for L1, L2 and L3 with and without glitches, coloured by the correlation with the CPA hypothesis (simulation)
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
rows += [("Registers", [cell(Z["l3"]["REG"].sum(1).astype(float), H), NA, NA, NA, NA]), ("S-box, R1", pr(["LS0"])), ("M-layer, R1", pr(["LM0"])), ("Later rounds", pr(later))]
print("columns: L1 | L2 eta=0 | L2 eta=1 | L3 eta=0 | L3 eta=1   (mean transitions, |r| with the summed CPA hypothesis)")
for lab, v in rows: print("%-18s %s" % (lab, "  ".join("%8.1f (%.2f)" % x if not np.isnan(x[0]) else "       -       " for x in v)))
cm = plt.get_cmap("OrRd").copy(); cm.set_bad("0.93")
def draw(sub, name, width, fs, kilo=False):
    Mn = np.array([[x[0] for x in v] for _, v in sub]); R = np.array([[x[1] for x in v] for _, v in sub])
    fig, ax = plt.subplots(figsize=(width, 0.8))
    ax.imshow(np.ma.masked_invalid(np.where(np.isnan(Mn), np.nan, np.nan_to_num(R))), cmap=cm, vmin=0, vmax=1, aspect="auto")
    for a in range(len(sub)):
        for b in range(5):
            if not np.isnan(Mn[a, b]): ax.text(b, a, ("%.0f" % Mn[a, b]) if (Mn[a, b] < 1000 or not kilo) else ("%.0fk" % (Mn[a, b] / 1000.0)), ha="center", va="center", fontsize=fs, color="white" if np.nan_to_num(R[a, b]) > 0.6 else "black")
    ax.set_xticks(range(5)); ax.set_xticklabels(["", "0", "1", "0", "1"], fontsize=fs + 0.4); ax.xaxis.tick_top(); ax.tick_params(length=0, pad=0.5); ax.tick_params(axis="y", pad=2)
    for x, t in ((0, "L1"), (1.5, "L2, $\\eta$:"), (3.5, "L3, $\\eta$:")): ax.text(x, -1.5, t, ha="center", va="bottom", fontsize=fs + 0.5)
    ax.set_yticks(range(len(sub))); ax.set_yticklabels([l for l, _ in sub], fontsize=fs + 0.3)
    for x in (0.5, 2.5): ax.axvline(x, color="black", lw=0.5)
    for x in (1.5, 3.5): ax.axvline(x, color="white", lw=0.7)
    for y in np.arange(0.5, len(sub) - 1): ax.axhline(y, color="white", lw=0.7)
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", pad_inches=0.01)
draw(rows[:4], "rca_layer_map_aes_compact_2026-11-15.pdf", 1.45, 6.0)
draw(rows[4:], "rca_layer_map_prince_compact_2026-11-15.pdf", 1.25, 6.0, kilo=True)
