#!/usr/bin/env python3
# Description: does the interconnect model (L3) describe measured CW305 power beyond the register model (L1)?
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, json, os, sys
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27"); sys.path.insert(0, os.path.join(AES, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, NP_INV
from analyze_layers import weights
w = weights(os.path.join(AES, "netmap.json")); W11 = 11
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int)
BITS = ((np.arange(256)[:, None] >> np.arange(8)[None, :]) & 1).astype(float)
meas = np.load(os.path.join(M, "silicon/openflow/openflow_cpa_5000.npz"))
Y = meas["traces"].astype(float); CT = meas["ct"].astype(np.int64); g = np.arange(256)
# A. partial correlation on the 2000 traces simulated for the measured plaintexts
ids, T3 = [], []
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); ids.append(int(os.path.basename(f)[1:6])); T3.append(d["T3"][W11])
ids = np.array(ids); T3 = np.array(T3, dtype=np.int64); N = len(ids)
L1 = T3 @ w["l1_state"]; L3 = T3 @ w["l3"]; Ym = Y[ids]
def resid(v, x):
    A = np.column_stack([np.ones(len(x)), x]); return v - A @ np.linalg.lstsq(A, v, rcond=None)[0]
l3r = resid(L3.astype(float), L1); Yr = resid(Ym, L1)
pr = (l3r - l3r.mean()) @ (Yr - Yr.mean(0)) / (np.linalg.norm(l3r - l3r.mean()) * np.linalg.norm(Yr - Yr.mean(0), axis=0))
print("A. partial r of L3 with the measurement after removing L1, N = %d (4.5 sigma level %.3f)" % (N, 4.5 / np.sqrt(N)))
print("   last-round samples 48..55:", " ".join("%+.3f" % v for v in pr[48:56]))
print("   largest |r| elsewhere (samples 0..47): %.3f" % np.abs(pr[:48]).max())
print("   r(L1, L3) in simulation: %.3f" % np.corrcoef(L1, L3)[0, 1])
# B. CPA on measured traces with the L3 hypothesis, the L3 hypothesis without its Hamming-distance part, and shuffled controls
WT = {k: np.array(v) for k, v in json.load(open(os.path.join(BASE, "layer_cpa.json")))["weights"].items()}
def cpa(wt, n):
    Yc = Y[:n] - Y[:n].mean(0); Yn = np.sqrt((Yc ** 2).sum(0)); rk = []
    for m in range(16):
        dx = NP_INV[CT[:n, m][:, None] ^ g[None, :]] ^ CT[:n, SR_SRC[m]][:, None]
        H = BITS[dx] @ wt[m]; Hc = H - H.mean(0)
        r = np.abs(Hc.T @ Yc) / (np.sqrt((Hc ** 2).sum(0))[:, None] * Yn[None, :] + 1e-30); s = r.max(1)
        rk.append(int((s > s[k10[m]]).sum()))
    return sum(r == 0 for r in rk)
dev = WT["L3"] - WT["L3"].mean(1, keepdims=True)          # per byte: weight differences between the 8 bits, no Hamming-distance part
rng = np.random.default_rng(1)
print("B. recovered key bytes on measured traces")
for n in (1000, 2000, 2159, 5000):
    ctrl = [cpa(np.array([rng.permutation(row) for row in dev]), n) for _ in range(20)]
    print("   N=%4d  L1 (HD) %2d  L3 %2d  L3 without HD part %2d  shuffled-weight control mean %.1f max %d" % (n, cpa(WT["L1"], n), cpa(WT["L3"], n), cpa(dev, n), np.mean(ctrl), max(ctrl)))
