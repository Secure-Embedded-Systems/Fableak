#!/usr/bin/env python3
# Description: fixed-versus-random TVLA capture and per-sample Welch t on the CW305 AES
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, time, numpy as np, chipwhisperer as cw
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from Crypto.Cipher import AES
import os; ROOT = os.environ.get("FABLEAK_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BS = os.environ.get("FABLEAK_BIT", os.path.join(ROOT, "board_flow", "work", "cw305_top_tq.bit"))
KEY = bytes(range(16)); TAG = os.environ.get("FABLEAK_TAG", ""); FIXED = bytes.fromhex("da39a3ee5e6b4b0d3255bfef95601890"); N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
scope = cw.scope(); target = cw.target(scope, cw.targets.CW305, bsfile=BS, force=False)
target.vccint_set(1.0); target.pll.pll_enable_set(True)
target.pll.pll_outenable_set(False, 0); target.pll.pll_outenable_set(True, 1); target.pll.pll_outenable_set(False, 2)
target.pll.pll_outfreq_set(10E6, 1); target.clkusbautooff = True; target.clksleeptime = 1
scope.gain.db = 25; scope.adc.samples = 64; scope.adc.offset = 0; scope.adc.basic_mode = "rising_edge"
scope.clock.clkgen_freq = 7.37E6; scope.clock.adc_src = "extclk_x4"; scope.trigger.triggers = "tio4"
scope.io.tio1 = "serial_rx"; scope.io.tio2 = "serial_tx"; scope.io.hs2 = "disabled"; time.sleep(0.5)
rng = np.random.default_rng(20260923); W, G, P = [], [], []
for i in range(N):
    g = int(rng.integers(0, 2)); pt = FIXED if g else rng.integers(0, 256, 16).astype(np.uint8).tobytes()   # interleaved at random
    tr = cw.capture_trace(scope, target, bytearray(pt), bytearray(KEY))
    if tr is None: continue
    assert bytes(tr.textout) == AES.new(KEY, AES.MODE_ECB).encrypt(pt)
    W.append(tr.wave); G.append(g); P.append(np.frombuffer(pt, np.uint8))
scope.dis(); target.dis()
W, G = np.array(W), np.array(G); np.savez(TAG + "tvla_%d.npz" % N, traces=W, group=G, pt=np.array(P), key=np.frombuffer(KEY, np.uint8))
def welch(a, b): return (a.mean(0) - b.mean(0)) / np.sqrt(a.var(0, ddof=1) / len(a) + b.var(0, ddof=1) / len(b))
t = welch(W[G == 1], W[G == 0]); i = int(np.abs(t).argmax())
print("N", len(W), "fixed", int(G.sum()), "random", int((G == 0).sum()), "max |t| %.1f at sample %d (cycle %.2f)" % (abs(t[i]), i, i / 4), "samples above 4.5:", int((np.abs(t) > 4.5).sum()), "of", len(t))
for n in (100, 200, 500):
    if n <= len(W): tn = welch(W[:n][G[:n] == 1], W[:n][G[:n] == 0]); print("  first %d traces: max |t| %.1f" % (n, np.abs(tn).max()))
fig, ax = plt.subplots(figsize=(7, 2.8)); ax.plot(np.abs(t), lw=0.9, color="#1f77b4"); ax.axhline(4.5, ls="--", color="0.3", lw=0.8)
for c in range(0, len(t), 4): ax.axvline(c, color="0.88", lw=0.4, zorder=0)
ax.set_xlabel("sample (4 per cycle)"); ax.set_ylabel("TVLA |t|"); ax.set_title("CW305 AES-128, fixed vs random, N=%d, silicon" % len(W), fontsize=10)
fig.tight_layout(); fig.savefig(TAG + "tvla_%d.png" % N, dpi=150)
