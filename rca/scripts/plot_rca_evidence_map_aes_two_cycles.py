#!/usr/bin/env python3
# Description: paper heat map of AES-P1 over two clock cycles (round-10 computation and ciphertext load), simulated transitions per layer and operation in 4 samples per cycle, with glitch count, correlation with the CPA hypothesis and key recovery per cycle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, re, contextlib
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
plt.rcParams.update({"font.family": "serif", "font.size": 7, "axes.labelweight": "bold"})
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); FIG = os.path.join(os.path.dirname(HERE), "figures")
with contextlib.redirect_stdout(io.StringIO()):
    import stage_timing_lastround as S
sys.path.insert(0, os.path.join(S.AES, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys]); A2 = []; A3 = []; CT = []
for f in sorted(glob.glob(os.path.join(S.M, "measured_vs_model/data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); A2.append(d["T2"][10:12].astype(np.int16)); A3.append(d["T3"][10:12].astype(np.int16)); CT.append([int(str(d["ct"])[2 * i:2 * i + 2], 16) for i in range(16)])
A2 = np.array(A2, float); A3 = np.array(A3, float); CT = np.array(CT, np.int64); HYP = A3[:, 1][:, opk == "state register"].sum(1)
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256, dtype=np.int64)[:, None]
HY = [HW[NP_INV[CT[:, m][None, :] ^ g] ^ CT[:, SR_SRC[m]][None, :]] for m in range(16)]
def rec(tr):
    if tr.std() == 0: return 0
    return int(sum((corr_rows(HY[m], tr) > corr_rows(HY[m], tr)[k10[m]]).sum() == 0 for m in range(16)))
def share(run, o):                   # time profile of trace 0 in the ciphertext cycle, applied to both cycles
    t = np.array([x for k, v in S.tog[run].items() if S.op(k) == o for x in v["times_ps"]]) // 5000
    return np.array([(t == i).sum() for i in range(4)], float) / max(len(t), 1)
rows = []; reg = [A3[:, c][:, opk == "state register"].sum(1) for c in (0, 1)]
rows.append(("State register", np.concatenate([reg[0].mean() * np.array([1, 0, 0, 0.]), reg[1].mean() * np.array([1, 0, 0, 0.])]), ["-", "%.2f" % np.corrcoef(reg[0], HYP)[0, 1], "%d" % rec(reg[0]), "-", "1.00", "16$^\\dagger$"]))
for A, run in ((A2, "cell"), (A3, "route")):
    for o, lab in (("SubBytes", "S-box logic"), ("ShiftRows and MixColumns", "MixColumns"), ("AddRoundKey", "AddRoundKey"), ("key schedule", "Key schedule")):
        z = []; st = []
        for c in (0, 1):
            x = A[:, c][:, opk == o]; tot = x.sum(1); G = tot - (x % 2).sum(1); const = tot.std() == 0
            z.append(tot.mean() * share(run, o)); st += ["%.0f" % G.mean(), "const." if const else "%.2f" % np.corrcoef(tot, HYP)[0, 1], "0" if const else "%d" % rec(tot)]
        rows.append((lab, np.concatenate(z), st))
print("AES-P1, N = %d: label | 4 samples round-10 cycle | 4 samples ciphertext cycle | glitches, r, bytes per cycle" % len(HYP))
for r in rows: print("%-15s %s | %s" % (r[0], " ".join("%6.0f" % v for v in r[1]), " ".join("%6s" % v for v in r[2])))
groups = [(0, 0, "L1: registers"), (1, 4, "L2: logic cells\n(cell delays)"), (5, 8, "L3: interconnect\n(interconnect\ndelays)")]
Z = np.array([r[1] for r in rows], float); n = len(rows)
fig, (ax, ar) = plt.subplots(1, 2, figsize=(4.15, 1.8), gridspec_kw={"width_ratios": [8, 7.4], "wspace": 0.02})
im = ax.imshow(np.where(Z >= 0.5, Z, np.nan), aspect="auto", cmap="YlOrRd", norm=LogNorm(vmin=10, vmax=1500), extent=(0.5, 8.5, n - 0.5, -0.5)); ax.set_facecolor("0.95")
for i in range(n):
    for j in range(8):
        z = Z[i, j]; ax.text(1 + j, i, ("%.0f" % z) if z >= 0.5 else "0", ha="center", va="center", fontsize=(6.4 if z < 999.5 else 5.6) if z >= 0.5 else 5.5, fontweight="bold" if z >= 0.5 else "normal", color="white" if z > 375 else "black" if z >= 0.5 else "0.6")
ax.set_yticks(range(n)); ax.set_yticklabels([r[0] for r in rows], fontweight="bold"); ax.tick_params(length=0, pad=2); ax.set_xticks(range(1, 9)); ax.set_xticklabels(["1", "2", "3", "4"] * 2, fontweight="bold"); ax.set_xlabel("sample of the clock cycle (5 ns each)", labelpad=1)
ar.set_xlim(0, 6); ar.set_ylim(n - 0.5, -0.5); ar.set_xticks([]); ar.set_yticks([])
for a in (ax, ar):
    for g0, g1, _ in groups[:-1]: a.axhline(g1 + 0.5, color="black", lw=0.7)
for y in np.arange(0.5, n - 1):
    if y not in [q[1] + 0.5 for q in groups]: ax.axhline(y, color="white", lw=0.5)
for x in (1.5, 2.5, 3.5, 5.5, 6.5, 7.5): ax.axvline(x, color="white", lw=0.5)
ax.axvline(4.5, color="black", lw=0.9); ar.axvline(3, color="black", lw=0.9)
for g0, g1, lab in groups: ax.text(-1.1, (g0 + g1) / 2.0, lab, ha="left", va="center", fontsize=6.8, fontweight="bold", transform=ax.get_yaxis_transform()); ax.plot([-0.56, -0.56], [g0 - 0.38, g1 + 0.38], color="black", lw=0.8, clip_on=False, transform=ax.get_yaxis_transform())
for i, r in enumerate(rows):
    for k, t in enumerate(r[2]): ar.text([0.7, 1.72, 2.55, 3.7, 4.72, 5.55][k], i, t, ha="center", va="center", fontsize=6.3, fontweight="bold" if k % 3 == 1 and re.match(r"^0\.[2-9]|^1\.", t) else "normal")
for x0 in (0.15, 3.15): ar.plot([x0, x0 + 2.7], [-1.38, -1.38], color="black", lw=0.6, clip_on=False)
for x0 in (0.6, 4.6): ax.plot([x0, x0 + 3.8], [-1.38, -1.38], color="black", lw=0.6, clip_on=False)
XS = [0.7, 1.72, 2.55, 3.7, 4.72, 5.55]
for k, t in enumerate(["glitches", "$r$", "bytes"] * 2): ar.text(XS[k], -0.62, t, ha="center", va="bottom", fontsize=5.5, fontweight="bold")
ax.set_xlim(0.5, 8.5); ax.set_ylim(n - 0.5, -0.5); ar.set_xlim(0, 6); ar.set_ylim(n - 0.5, -0.5)
for a, x, t in ((ax, 2.5, "round 10"), (ax, 6.5, "ciphertext load"), (ar, 1.5, "round 10"), (ar, 4.5, "ciphertext load")): a.text(x, -1.45, t, ha="center", va="bottom", fontsize=6.6, fontweight="bold")
ax.text(4.5, -0.62, "transitions per sample", ha="center", va="bottom", fontsize=6.5, fontweight="bold")
TK = [10, 100, 1000]
p = ar.get_position(); cax = fig.add_axes([p.x0 + 0.30 * p.width, p.y0 - 0.085, 0.66 * p.width, 0.035]); cb = fig.colorbar(im, cax=cax, orientation="horizontal"); cb.set_ticks(TK); cb.set_ticklabels([str(v) for v in TK]); cb.ax.tick_params(length=1.5, pad=1, labelsize=5.8); cb.outline.set_linewidth(0.5); cb.ax.minorticks_off()
[l.set_fontweight("bold") for l in cb.ax.get_xticklabels()]; fig.text(p.x0 + 0.27 * p.width, p.y0 - 0.068, "scale", ha="right", va="center", fontsize=6, fontweight="bold")
fig.savefig(os.path.join(FIG, "rca_evidence_map_aes_two_cycles_2026-11-16.pdf"), bbox_inches="tight", pad_inches=0.01)
