#!/usr/bin/env python3
# Description: compare the simulated L1, L2, L3 power of AES-P1 with measured CW305 traces, same plaintexts
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, json, os, sys
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27")
sys.path.insert(0, os.path.join(AES, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows
from analyze_layers import weights
w = weights(os.path.join(AES, "netmap.json"))
meas = np.load(os.path.join(M, "silicon/openflow/openflow_cpa_5000.npz"))
ids, T2, T3 = [], [], []
for f in sorted(glob.glob(os.path.join(BASE, "data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); i = int(os.path.basename(f)[1:6])
    ct = str(d["ct"]); assert ct == bytes(meas["ct"][i].astype(np.uint8)).hex(), i   # simulation and board agree on the ciphertext
    ids.append(i); T2.append(d["T2"]); T3.append(d["T3"])
ids = np.array(ids); T2 = np.array(T2, dtype=np.int64); T3 = np.array(T3, dtype=np.int64); N = len(ids)
Y = meas["traces"][ids].astype(float); CT = meas["ct"][ids].astype(np.int64)
# per-cycle model values, N x 12 cycles
MOD = {"L1": T3 @ w["l1_state"], "L2": T2 @ w["l2"], "L3": T3 @ w["l3"]}
def corr(a, B):                       # a: N, B: N x S -> S
    a = a - a.mean(); B = B - B.mean(0); d = np.sqrt((a @ a) * (B * B).sum(0))
    return np.where(d > 0, (a @ B) / np.where(d > 0, d, 1), 0.0)
out = {"N": int(N)}
print("N = %d matched traces, 64 samples (4 per clock cycle)" % N)
# 1. alignment: which sample follows model cycle c best
best = {}
for k, V in MOD.items():
    R = np.array([corr(V[:, c], Y) for c in range(12)])          # 12 x 64
    c, s = np.unravel_index(np.abs(R).argmax(), R.shape); best[k] = (int(c), int(s), float(R[c, s]))
    print("%s  strongest model cycle %2d at sample %2d, r = %+.3f" % (k, c, s, R[c, s]))
# 2. last-round cycle (window 11): r of each model with the measurement, per sample
W11 = 11; X = {k: V[:, W11] for k, V in MOD.items()}
out["last_round"] = {}
for k in X:
    r = corr(X[k], Y); s = int(np.abs(r).argmax())
    out["last_round"][k] = {"sample": s, "r": float(r[s]), "r_per_sample": [float(v) for v in r]}
    print("last round  %s  peak r = %+.3f at sample %d  (r^2 = %.3f)" % (k, r[s], s, r[s] ** 2))
# 3. joint fit at the sample where the measurement follows the models best
s = out["last_round"]["L3"]["sample"]; y = Y[:, s]
def r2(cols):
    A = np.column_stack([np.ones(N)] + [X[c] for c in cols]); res = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    return 1 - res.var() / y.var()
out["r2"] = {"+".join(c): float(r2(c)) for c in (["L1"], ["L2"], ["L3"], ["L1", "L2"], ["L1", "L3"], ["L1", "L2", "L3"])}
print("R^2 of the measured sample %d: " % s + ", ".join("%s %.3f" % kv for kv in out["r2"].items()))
print("model-to-model r: L1-L2 %.3f, L1-L3 %.3f, L2-L3 %.3f" % (np.corrcoef(X["L1"], X["L2"])[0, 1], np.corrcoef(X["L1"], X["L3"])[0, 1], np.corrcoef(X["L2"], X["L3"])[0, 1]))
# 4. key recovery on the same N traces: measurement and each model
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256, dtype=np.int64)[:, None]
H = [HW[NP_INV[CT[:, m][None, :] ^ g] ^ CT[:, SR_SRC[m]][None, :]] for m in range(16)]
def rec(tr): return int(sum((corr_rows(H[m], tr) > corr_rows(H[m], tr)[k10[m]]).sum() == 0 for m in range(16)))
def rec_meas():
    n = 0
    for m in range(16):
        c = np.max([corr_rows(H[m], Y[:, j]) for j in range(Y.shape[1])], 0); n += int((c > c[k10[m]]).sum() == 0)
    return n
out["recovered"] = {"measured": rec_meas(), **{k: rec(X[k]) for k in X}}
print("recovered key bytes at N = %d:" % N, out["recovered"])
json.dump(out, open(os.path.join(BASE, "compare_N%d.json" % N), "w"), indent=1)
