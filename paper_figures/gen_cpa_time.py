#!/usr/bin/env python3
# Description: Per-bin CPA versus time on AES and PRINCE
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, json, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.environ.get("FABLEAK_ROOT", os.path.dirname(HERE))
AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27"); PRI = os.path.join(M, "prince"); FINE = os.path.join(M, "aes_fine", "data")
sys.path.insert(0, os.path.join(AES, "sca")); sys.path.insert(0, os.path.join(PRI, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows  # noqa
from common_n1000 import hyp_hw, true_key_nibbles  # noqa
def resid(Y, x):
    X = np.column_stack([np.ones(len(x)), x]); R = Y - X @ np.linalg.lstsq(X, Y, rcond=None)[0]; R[:, Y.std(0) == 0] = 0.0; return R
def run(P, hyps, tk, name):
    nb = P.shape[1]; r0 = np.zeros(nb, int); rc = np.zeros((nb, len(hyps)))
    for b in range(nb):
        p = P[:, b]
        if p.std() == 0: continue
        for u, H in enumerate(hyps):
            c = corr_rows(H, p); rc[b, u] = c[tk[u]]; r0[b] += int(c.argmax() == tk[u] and c[tk[u]] > np.delete(c, tk[u]).max())
    print(" %-8s max units at rank 0: %d at %.1f ns; max correct |r| %.3f" % (name, r0.max(), 0.1 * r0.argmax() if nb == 200 else 0.1 * r0.argmax(), rc.max()))
    return {"rank0": r0.tolist(), "r_true": rc.tolist()}
# ---- AES
files = sorted(glob.glob(os.path.join(FINE, "f*.npz"))); L = {k: [] for k in ("L1", "L2", "L3")}; ct = []
for f in files:
    d = np.load(f, allow_pickle=True)
    for k in L: L[k].append(d[k])
    ct.append([int(str(d["ct"])[2*i:2*i+2], 16) for i in range(16)])
L = {k: np.array(v, float) for k, v in L.items()}; ct = np.array(ct, dtype=np.int64); N = len(ct)
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256, dtype=np.int64)[:, None]
H = [HW[NP_INV[ct[:, m][None, :] ^ g] ^ ct[:, SR_SRC[m]][None, :]].astype(float) for m in range(16)]
L["L3resL1"] = resid(L["L3"], L["L1"].sum(1))
print("AES N", N); A = {"N": N, "t_ns": (np.arange(200) * 0.1).tolist()}
for k in ("L1", "L2", "L3", "L3resL1"): A[k] = run(L[k], H, k10, k)
json.dump(A, open(os.path.join(HERE, "cpa_time_aes.json"), "w"))
d3 = np.load(os.path.join(PRI, "build", "n1000_l3.npz"), allow_pickle=True); d2 = np.load(os.path.join(PRI, "build", "n1000_l2.npz"), allow_pickle=True)
pts = d3["pts"].astype(np.uint64); Hp = hyp_hw(pts); tk = true_key_nibbles(); hyps = [Hp[:, nib, :].T for nib in range(16)]
Q = {"L1": d3["P"][:, 0].astype(float), "L2": d2["P"][:, 1].astype(float), "L3": d3["P"][:, 2].astype(float)}; Q["L3resL1"] = resid(Q["L3"], Q["L1"].sum(1))
print("PRINCE N", len(pts)); B = {"N": int(len(pts)), "t_ns": (np.arange(840) * 0.1).tolist()}
for k in ("L1", "L2", "L3", "L3resL1"): B[k] = run(Q[k], hyps, tk, k)
json.dump(B, open(os.path.join(HERE, "cpa_time_prince.json"), "w")); print("wrote cpa_time_aes.json, cpa_time_prince.json")
