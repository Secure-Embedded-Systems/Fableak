#!/usr/bin/env python3
# Description: paper heat maps for a two-column float with the layer of each row group written out, simulated activity per layer and operation in 4 samples of the assessed clock cycle, with glitch count, correlation and key recovery per row (AES-P1 and PRINCE-P1)
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, re, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.labelweight": "bold"})
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FIG = os.path.join(os.path.dirname(HERE), "figures")
with contextlib.redirect_stdout(io.StringIO()):
    import stage_timing_lastround as S
    import prince_ops_analysis as P
sys.path.insert(0, os.path.join(S.AES, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows
from common_n1000 import hyp_hw, true_key_nibbles
def draw(rows, groups, name, xlabel, head, height):
    """rows: (label, 4 sample counts, glitches, r text, recovery text); groups: (first row, last row, label)"""
    Z = np.array([r[1] for r in rows], float); n = len(rows)
    fig, (ax, ar) = plt.subplots(1, 2, figsize=(3.05, height), gridspec_kw={"width_ratios": [4, 3.3], "wspace": 0.02})
    im = ax.imshow(np.where(Z >= 0.5, Z, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=10, vmax=max(1500, Z.max())), extent=(0.5, 4.5, n - 0.5, -0.5)); ax.set_facecolor("0.95")
    for i in range(n):
        for j in range(4):
            z = Z[i, j]; ax.text(1 + j, i, ("%.0f" % z) if z >= 0.5 else "0", ha="center", va="center", fontsize=(7.4 if z < 9999 else 6.4) if z >= 0.5 else 6, fontweight="bold" if z >= 0.5 else "normal", color="white" if z > 0.25 * max(1500, Z.max()) else "black" if z >= 0.5 else "0.6")
    ax.set_yticks(range(n)); ax.set_yticklabels([r[0] for r in rows], fontweight="bold"); ax.tick_params(length=0, pad=2); ax.set_xticks(range(1, 5)); [l.set_fontweight("bold") for l in ax.get_xticklabels()]; ax.set_xlabel(xlabel, labelpad=1)
    ar.set_xlim(0, 3); ar.set_ylim(n - 0.5, -0.5); ar.set_xticks([]); ar.set_yticks([])
    for a in (ax, ar):
        for g0, g1, _ in groups[:-1]: a.axhline(g1 + 0.5, color="black", lw=0.7)
    for y in np.arange(0.5, n - 1): ax.axhline(y, color="white", lw=0.5) if y not in [g[1] + 0.5 for g in groups] else None
    for x in (1.5, 2.5, 3.5): ax.axvline(x, color="white", lw=0.5)
    for g0, g1, lab in groups: ax.text(-1.62, (g0 + g1) / 2.0, lab, ha="left", va="center", fontsize=7.5, fontweight="bold", transform=ax.get_yaxis_transform()); ax.plot([-0.82, -0.82], [g0 - 0.38, g1 + 0.38], color="black", lw=0.8, clip_on=False, transform=ax.get_yaxis_transform())
    for i, r in enumerate(rows):
        for k, t in enumerate(r[2:5]): ar.text(0.5 + k, i, t, ha="center", va="center", fontsize=7, fontweight="bold" if k == 1 and re.match(r"^0\.[2-9]|^1\.", t) else "normal")
    for k, t in enumerate(head): ar.text(0.5 + k, -0.7, t, ha="center", va="bottom", fontsize=7.3, fontweight="bold")
    ax.text(2.5, -0.7, "transitions", ha="center", va="bottom", fontsize=7.3, fontweight="bold")
    TK = [10, 100, 1000] if Z.max() < 5000 else [10, 100, 1000, 10000]
    p = ar.get_position(); cax = fig.add_axes([p.x0 + 0.36 * p.width, p.y0 - 0.1, 0.6 * p.width, 0.04]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_ticks(TK); cb.set_ticklabels(["10", "$10^2$", "$10^3$", "$10^4$"][:len(TK)]); cb.ax.tick_params(length=1.5, pad=1, labelsize=5.8); cb.outline.set_linewidth(0.5); cb.ax.minorticks_off()
    [l.set_fontweight("bold") for l in cb.ax.get_xticklabels()]; fig.text(p.x0 + 0.32 * p.width, p.y0 - 0.08, "scale", ha="right", va="center", fontsize=6, fontweight="bold")
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", pad_inches=0.01)
# ---------------- AES, assessed cycle (model cycle 11), N = 2000
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys]); T2 = []; T3 = []; CT = []
for f in sorted(glob.glob(os.path.join(S.M, "measured_vs_model/data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); T2.append(d["T2"][11].astype(np.int16)); T3.append(d["T3"][11].astype(np.int16)); CT.append([int(str(d["ct"])[2 * i:2 * i + 2], 16) for i in range(16)])
T2 = np.array(T2, float); T3 = np.array(T3, float); CT = np.array(CT, np.int64); HD = T3[:, opk == "state register"].sum(1)
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256, dtype=np.int64)[:, None]
HY = [HW[NP_INV[CT[:, m][None, :] ^ g] ^ CT[:, SR_SRC[m]][None, :]] for m in range(16)]
def rec(tr):
    if tr.std() == 0: return 0
    return int(sum((corr_rows(HY[m], tr) > corr_rows(HY[m], tr)[k10[m]]).sum() == 0 for m in range(16)))
def share(run, o):
    t = np.array([x for k, v in S.tog[run].items() if S.op(k) == o for x in v["times_ps"]]) // 5000
    return np.array([(t == i).sum() for i in range(4)], float) / max(len(t), 1)
rows = [("State register", HD.mean() * np.array([1, 0, 0, 0.]), "-", "1.00", "16$^\\dagger$")]
for T, run in ((T2, "cell"), (T3, "route")):
    for o, lab in (("SubBytes", "S-box logic"), ("ShiftRows and MixColumns", "MixColumns"), ("AddRoundKey", "AddRoundKey"), ("key schedule", "Key schedule")):
        x = T[:, opk == o]; tot = x.sum(1); G = tot - (x % 2).sum(1); const = tot.std() == 0
        rows.append((lab, tot.mean() * share(run, o), "%.0f" % G.mean(), "const." if const else "%.2f" % np.corrcoef(tot, HD)[0, 1], "0" if const else "%d" % rec(tot)))
print("AES-P1, N = %d: label | 4 samples | glitches | r with HD | bytes recovered" % len(HD))
for r in rows: print("%-16s %s  %6s %6s %5s" % (r[0], " ".join("%7.1f" % v for v in r[1]), r[2], r[3], r[4]))
draw(rows, [(0, 0, "L1: registers"), (1, 4, "L2: logic cells\n(cell delays)"), (5, 8, "L3: interconnect\n(interconnect\ndelays)")], "rca_evidence_map_aes_wide_2026-11-16.pdf", "sample of the cycle (5 ns each)", ["glitches", "$r$", "bytes"], 1.62)
# ---------------- PRINCE, the single clock cycle, N = 1000
Z = P.Z; G = P.G; pts = Z["l3"]["pts"]; H3 = hyp_hw(pts); kk = true_key_nibbles(); H = P.H; log = [str(x) for x in Z["l3"]["logical"]]
def recn(x, nib):
    if x.std() == 0: return False
    r = np.abs(np.array([np.corrcoef(x, H3[:, nib, c])[0, 1] if H3[:, nib, c].std() > 0 else 0 for c in range(16)])); return (r > r[kk[nib]] + 1e-12).sum() == 0
def idx(pred): return [i for i, l in enumerate(log) if pred(l)]
later = [g for g in G if g not in ("IW", "LS0", "LM0")]
rows = []; reg = Z["l3"]["REG"].astype(float)
rows.append(("Registers", reg.mean(0).reshape(4, 21).sum(1), "-", "%.2f" % np.corrcoef(reg.sum(1), H)[0, 1], "%d" % sum(recn(reg.sum(1), n) for n in range(16))))
for run in ("l2", "l3"):
    T = Z[run]["T"].astype(float)
    for lab, gs in (("S-box, round 1", ["LS0"]), ("M-layer, round 1", ["LM0"]), ("Later rounds", later)):
        gi = [G.index(x) for x in gs]; X = Z[run]["X"][:, gi].sum(1).astype(float); tot = X.sum(1); F = Z[run]["F"][:, gi].sum(1).astype(float)
        if gs == ["LS0"]: n = sum(recn(T[:, idx(lambda l, a=4 * nb: re.match(r"LS0_(\d+)$", l) and a <= int(l[4:]) < a + 4)].sum(1), nb) for nb in range(16))
        else: sel = idx(lambda l: any(l.startswith(x if x in ("IW", "FW") else x + "_") or l.startswith(x) for x in gs)); n = sum(recn(T[:, sel].sum(1), nb) for nb in range(16))
        ctrl = "$^\\dagger$" if (gs == ["LS0"] and (tot - F).mean() < 0.01) else ""
        rows.append((lab, X.mean(0).reshape(4, 21).sum(1), "%.0f" % (tot - F).mean(), "%.2f" % np.corrcoef(tot, H)[0, 1], "%d%s" % (n, ctrl)))
print("PRINCE-P1, N = %d: label | 4 samples | glitches | r with hypothesis | nibbles recovered" % len(H))
for r in rows: print("%-18s %s  %6s %6s %5s" % (r[0], " ".join("%8.1f" % v for v in r[1]), r[2], r[3], r[4]))
draw(rows, [(0, 0, "L1: registers"), (1, 3, "L2: logic cells\n(cell delays)"), (4, 6, "L3: interconnect\n(interconnect\ndelays)")], "rca_evidence_map_prince_wide_2026-11-16.pdf", "sample of the cycle (21 ns each)", ["glitches", "$r$", "nibbles"], 1.35)
