#!/usr/bin/env python3
# Description: most active register bits, cells and nets of AES-P1 in the ciphertext-load cycle, and a compact root-cause heat map per AES operation
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, re, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 7})
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "measured_vs_model"); FIG = os.path.join(os.path.dirname(HERE), "figures"); RES = os.path.join(os.path.dirname(HERE), "results"); sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()): import stage_timing_lastround as S
keys = sorted(S.nm); K = len(keys); opk = np.array([S.op(k) for k in keys]); C = 11
T2 = []; T3 = []
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); T2.append(d["T2"][C].astype(np.int16)); T3.append(d["T3"][C].astype(np.int16))
T2 = np.array(T2, float); T3 = np.array(T3, float); N = len(T2); HD = T3[:, opk == "state register"].sum(1)
def rcol(X):                                                          # correlation of every column with HD
    Xc = X - X.mean(0); h = HD - HD.mean(); d = np.sqrt((Xc * Xc).sum(0) * (h @ h)); return np.where(d > 0, (h @ Xc) / np.where(d > 0, d, 1), 0.0)
def ctype(k):
    full = S.full_of.get(k); return S.drv[full][0] if full else "?"
def name(k): return re.sub(r"\$abc\$\d+\$|\$techmap\d*|\$auto\$", "", S.nm[k]["net"])[:58]
out = open(os.path.join(RES, "rca_top_toggles_2026-11-15.txt"), "w")
def say(s=""):
    print(s); out.write(s + "\n")
say("AES-P1, ciphertext-load cycle (model cycle 11), N = %d simulated traces" % N)
reg = [i for i in range(K) if S.nm[keys[i]]["cell"] == "FF"]; m3 = T3.mean(0); m2 = T2.mean(0); r3 = rcol(T3); r2 = rcol(T2)
st = [i for i in reg if opk[i] == "state register"]; p = m3[st]
say("\nL1 register bits. State register: %d bits, toggle probability %.3f to %.3f (mean %.3f)" % (len(st), p.min(), p.max(), p.mean()))
say("%-30s %-10s %-34s %8s" % ("site", "cell type", "register bit", "toggles"))
for i in sorted(st, key=lambda i: -m3[i])[:8]: say("%-30s %-10s %-34s %8.3f" % (keys[i], ctype(keys[i]), name(keys[i]), m3[i]))
for lab in ("key register", "ciphertext and other registers"):
    g = [i for i in reg if opk[i] == lab]; a = m3[g]; say("%s: %d bits, %d toggle in every trace, %d never, %d sometimes (mean %.2f)" % (lab, len(g), (a == 1).sum(), (a == 0).sum(), ((a > 0) & (a < 1)).sum(), a[(a > 0) & (a < 1)].mean() if ((a > 0) & (a < 1)).any() else 0))
log = [i for i in range(K) if S.nm[keys[i]]["cell"] != "FF"]
for lab, m, r, other in (("L2 cells (cell delays)", m2, r2, m3), ("L3 nets (interconnect delays)", m3, r3, m2)):
    for what, sel in (("most transitions on average, key schedule excluded", [i for i in log if opk[i] != "key schedule"]), ("most transitions on average, key schedule", [i for i in log if opk[i] == "key schedule"])):
        say("\n%s: %s" % (lab, what))
        say("%-22s %-7s %-24s %-58s %6s %6s %7s %5s" % ("site (output pin)", "type", "operation", "signal name", "trans", "other", "r(HD)", "segs"))
        for i in sorted(sel, key=lambda i: -m[i])[:8]:
            v = S.nm[keys[i]]; say("%-22s %-7s %-24s %-58s %6.2f %6.2f %+7.3f %5d" % (keys[i], ctype(keys[i]), opk[i], name(keys[i]), m[i], other[i], r[i], v["wires"] + v["pips"]))
    sel = [i for i in log if opk[i] != "key schedule"]
    say("\n%s: strongest correlation with the state-register Hamming distance" % lab)
    for i in sorted(sel, key=lambda i: -abs(r[i]))[:8]:
        v = S.nm[keys[i]]; say("%-22s %-7s %-24s %-58s %6.2f %6.2f %+7.3f %5d" % (keys[i], ctype(keys[i]), opk[i], name(keys[i]), m[i], other[i], r[i], v["wires"] + v["pips"]))
out.close()
# compact heat map: rows = operations, columns = functional, glitches with cell delays, glitches with interconnect delays
OPS = ["SubBytes", "ShiftRows and MixColumns", "AddRoundKey", "key schedule"]; LAB = ["SubBytes", "MixColumns", "AddRoundKey", "Key schedule"]
M = np.zeros((4, 3)); R = np.full((4, 3), np.nan)
cor = lambda x: np.corrcoef(x, HD)[0, 1] if x.std() > 0 else np.nan
for a, o in enumerate(OPS):
    s = opk == o; F = (T3[:, s] % 2).sum(1); G2 = T2[:, s].sum(1) - (T2[:, s] % 2).sum(1); G3 = T3[:, s].sum(1) - F
    for b, x in enumerate((F, G2, G3)): M[a, b] = x.mean(); R[a, b] = cor(x)
fig, ax = plt.subplots(figsize=(3.45, 1.55))
im = ax.imshow(np.nan_to_num(R), cmap="Reds", vmin=0, vmax=0.6, aspect="auto")
for a in range(4):
    for b in range(3):
        t = "%.0f  ($r$ = %.2f)" % (M[a, b], R[a, b]) if not np.isnan(R[a, b]) else "%.0f  (constant)" % M[a, b]
        ax.text(b, a, t, ha="center", va="center", fontsize=6.5, color="white" if R[a, b] > 0.4 else "black")
ax.set_xticks(range(3)); ax.set_xticklabels(["Functional\ntransitions", "Glitches,\ncell delays", "Glitches,\ninterconnect delays"]); ax.xaxis.tick_top(); ax.tick_params(length=0)
ax.set_yticks(range(4)); ax.set_yticklabels(LAB)
for x in (0.5, 1.5): ax.axvline(x, color="white", lw=1)
for y in (0.5, 1.5, 2.5): ax.axhline(y, color="white", lw=1)
cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.02); cb.set_label("$r$ with register HD", fontsize=6.5); cb.ax.tick_params(labelsize=6)
fig.savefig(os.path.join(FIG, "rca_ops_heatmap_2026-11-15.pdf"), bbox_inches="tight", pad_inches=0.01)
