#!/usr/bin/env python3
# Description: random-plaintext capture and last-round HD CPA per key byte on the CW305 AES
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, time, numpy as np, chipwhisperer as cw
from Crypto.Cipher import AES
import os; ROOT = os.environ.get("FABLEAK_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "aes_naive_sca_L1L2L3_2026-07-27", "sca"))
from aescore import key_expansion, SR_SRC, NP_INV, HW   # same hypothesis as the paper
import os; ROOT = os.environ.get("FABLEAK_ROOT", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BS = os.environ.get("FABLEAK_BIT", os.path.join(ROOT, "board_flow", "work", "cw305_top_tq.bit"))
KEY = bytes(range(16)); TAG = os.environ.get("FABLEAK_TAG", ""); N = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
scope = cw.scope(); target = cw.target(scope, cw.targets.CW305, bsfile=BS, force=False)
target.vccint_set(1.0); target.pll.pll_enable_set(True)
target.pll.pll_outenable_set(False, 0); target.pll.pll_outenable_set(True, 1); target.pll.pll_outenable_set(False, 2)
target.pll.pll_outfreq_set(10E6, 1); target.clkusbautooff = True; target.clksleeptime = 1
scope.gain.db = 25; scope.adc.samples = 64; scope.adc.offset = 0; scope.adc.basic_mode = "rising_edge"
scope.clock.clkgen_freq = 7.37E6; scope.clock.adc_src = "extclk_x4"; scope.trigger.triggers = "tio4"
scope.io.tio1 = "serial_rx"; scope.io.tio2 = "serial_tx"; scope.io.hs2 = "disabled"; time.sleep(0.5)
rng = np.random.default_rng(20260924); W, C = [], []
for i in range(N):
    pt = rng.integers(0, 256, 16).astype(np.uint8).tobytes()
    tr = cw.capture_trace(scope, target, bytearray(pt), bytearray(KEY))
    if tr is None: continue
    ct = bytes(tr.textout); assert ct == AES.new(KEY, AES.MODE_ECB).encrypt(pt)
    W.append(tr.wave); C.append(np.frombuffer(ct, np.uint8))
scope.dis(); target.dis()
W, C = np.array(W), np.array(C).astype(int); np.savez(TAG + "cpa_%d.npz" % N, traces=W, ct=C, key=np.frombuffer(KEY, np.uint8))
k10 = np.frombuffer(key_expansion(KEY)[10], dtype=np.uint8).astype(int); HWt = np.array([bin(x).count("1") for x in range(256)])
def cpa(W, C):                                   # rank of the correct byte, max |r| over samples
    Wc = W - W.mean(0); Wn = np.sqrt((Wc ** 2).sum(0)); ranks, mtd = [], []
    for m in range(16):
        H = HWt[NP_INV[C[:, m][:, None] ^ np.arange(256)[None, :]] ^ C[:, SR_SRC[m]][:, None]].astype(float)
        Hc = H - H.mean(0); r = np.abs(Hc.T @ Wc) / (np.sqrt((Hc ** 2).sum(0))[:, None] * Wn[None, :]); s = r.max(1)
        ranks.append(int((s > s[k10[m]]).sum()))
    return ranks
for n in (200, 500, 1000, 2000, len(W)):
    if n <= len(W): rk = cpa(W[:n], C[:n]); print("N=%5d bytes at rank 0: %2d/16  ranks %s" % (n, sum(r == 0 for r in rk), rk))
