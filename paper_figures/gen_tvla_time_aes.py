#!/usr/bin/env python3
# Description: Per-layer TVLA versus time on AES, 100 ps bins
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, json, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
M = os.environ.get("FABLEAK_ROOT", os.path.dirname(HERE))
AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27"); PRI = os.path.join(M, "prince"); FINE = os.path.join(M, "aes_fine", "data")
sys.path.insert(0, os.path.join(AES, "sca")); sys.path.insert(0, os.path.join(PRI, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, NP_INV  # noqa
from common_n1000 import welch_all  # noqa
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int)
files = sorted(glob.glob(os.path.join(FINE, "f*.npz"))); L1, L2, L3, ct = [], [], [], []
for f in files:
    d = np.load(f, allow_pickle=True)
    if len(str(d["ct"])) != 32: continue
    L1.append(d["L1"]); L2.append(d["L2"]); L3.append(d["L3"]); ct.append([int(str(d["ct"])[2*i:2*i+2], 16) for i in range(16)])
L1, L2, L3, ct = np.array(L1, float), np.array(L2, float), np.array(L3, float), np.array(ct, dtype=np.int64); N, nb = L1.shape
cols = []
for m in range(16):
    v = NP_INV[ct[:, m] ^ k10[m]] ^ ct[:, SR_SRC[m]]; cols += [((v >> b) & 1) for b in range(8)]
B = np.stack(cols, 1).astype(float)
def resid(y, x):
    X = np.column_stack([np.ones(len(y)), x]); b, *_ = np.linalg.lstsq(X, y, rcond=None); return y - X @ b
L1tot = L1.sum(1)
R3 = np.column_stack([resid(L3[:, b], L1tot) if L3[:, b].std() > 0 else L3[:, b] for b in range(nb)])
def ttrace(P): return np.array([welch_all(P[:, b], B).max() if P[:, b].std() > 0 else 0.0 for b in range(nb)])
t = {"L1": ttrace(L1), "L2": ttrace(L2), "L3": ttrace(L3), "L3resL1": ttrace(R3)}
tt = np.arange(nb) * 0.1
json.dump({"N": N, "t_ns": tt.tolist(), **{k: v.tolist() for k, v in t.items()}}, open(os.path.join(HERE, "tvla_time_aes.json"), "w"))
print("N", N, "bins", nb); [print(k, "max %.2f at %.1f ns, bins>4.5: %d" % (v.max(), tt[v.argmax()], int((v > 4.5).sum()))) for k, v in t.items()]
