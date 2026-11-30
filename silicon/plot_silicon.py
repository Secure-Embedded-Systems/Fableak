#!/usr/bin/env python3
# Description: silicon AES on CW305, open-flow bitstream, TVLA per cycle (detects) and CPA bytes at rank 0 versus N (recovers)
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import os; ROOT = os.environ.get("FABLEAK_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "aes_naive_sca_L1L2L3_2026-07-27", "sca"))
from aescore import key_expansion, SR_SRC, NP_INV
KEY = bytes(range(16)); k10 = np.frombuffer(key_expansion(KEY)[10], dtype=np.uint8).astype(int); HW = np.array([bin(x).count("1") for x in range(256)])
def welch(a, b): return (a.mean(0) - b.mean(0)) / np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b))
def rank0(W, C):
    Wc = W - W.mean(0); Wn = np.sqrt((Wc ** 2).sum(0)); n = 0
    for m in range(16):
        H = HW[NP_INV[C[:, m][:, None] ^ np.arange(256)[None, :]] ^ C[:, SR_SRC[m]][:, None]].astype(float); Hc = H - H.mean(0)
        r = np.abs(Hc.T @ Wc) / (np.sqrt((Hc ** 2).sum(0))[:, None] * Wn[None, :]); s = r.max(1); n += int((s > s[k10[m]]).sum() == 0)
    return n
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = [("open-flow bitstream", os.path.join(HERE, "openflow", "openflow_tvla_1000.npz"), os.path.join(HERE, "openflow", "openflow_cpa_5000.npz"), "#d62728")]
Ns = [100, 200, 300, 500, 700, 1000, 1500, 2000, 3000, 4000, 5000]
fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.7))
for name, ft, fc, col in SETS:
    d = np.load(ft); W, G = d["traces"], d["group"]; t = np.abs(welch(W[G == 1], W[G == 0]))
    ax[0].plot(np.arange(len(t)) / 4, t, color=col, lw=1.0, label=name)
    c = np.load(fc); Wc, C = c["traces"], c["ct"].astype(int); r = [rank0(Wc[:n], C[:n]) for n in Ns]
    ax[1].plot(Ns, r, "o-", color=col, ms=3, lw=1.0, label=name); print(name, "rank0 vs N:", dict(zip(Ns, r)), "TVLA max %.1f at cycle %.2f" % (t.max(), t.argmax() / 4))
ax[0].axhline(4.5, ls="--", color="0.3", lw=0.8); ax[0].set_xlabel("clock cycle after trigger"); ax[0].set_ylabel("TVLA |t|, N = 1000"); ax[0].set_title("(a) TVLA detects: max |t| = %.1f at the last round" % t.max(), fontsize=9)
ax[0].axvspan(12, 13, color="#ffe8c0", alpha=0.6, zorder=0); ax[0].text(12.5, ax[0].get_ylim()[1] * 0.93, "last round", ha="center", fontsize=7)
ax[1].set_xscale("log"); ax[1].set_xlabel("traces N"); ax[1].set_ylabel("key bytes at rank 0 (of 16)"); ax[1].set_ylim(-0.5, 16.5); ax[1].set_yticks([0, 4, 8, 12, 16]); ax[1].set_title("(b) CPA recovers: 16 of 16 key bytes by N = %d" % min(n for n, k in zip(Ns, r) if k == 16), fontsize=9)
ax[1].axhline(16, color="0.8", lw=0.6); ax[1].annotate("8/16 at N = 1000", (1000, 8), xytext=(1150, 4), fontsize=7, arrowprops=dict(arrowstyle="-", lw=0.6))
fig.suptitle("CW305 XC7A35T silicon, open-flow AES-128 bitstream, whole design, CW-Lite at 40 MS/s", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "silicon_aes_summary.png"), dpi=170); fig.savefig(os.path.join(HERE, "silicon_aes_summary.pdf")); print("wrote silicon_aes_summary.png")
