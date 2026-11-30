#!/usr/bin/env python3
# Description: AES-P1 per-byte CPA in the ciphertext-load cycle, restricted to the nets of one AES operation, functional transitions and glitches separately
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, contextlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()): import stage_timing_lastround as S
sys.path.insert(0, os.path.join(S.AES, "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys]); C = 11; T2 = []; T3 = []; CT = []
for f in sorted(glob.glob(os.path.join(S.M, "measured_vs_model/data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); T2.append(d["T2"][C].astype(np.int16)); T3.append(d["T3"][C].astype(np.int16)); CT.append([int(str(d["ct"])[2 * i:2 * i + 2], 16) for i in range(16)])
T = {"cell": np.array(T2, float), "interconnect": np.array(T3, float)}; CT = np.array(CT, np.int64); N = len(CT)
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256, dtype=np.int64)[:, None]
H = [HW[NP_INV[CT[:, m][None, :] ^ g] ^ CT[:, SR_SRC[m]][None, :]] for m in range(16)]
def rec(tr):
    if tr.std() == 0: return 0, 0.0
    c = [corr_rows(H[m], tr) for m in range(16)]; return int(sum((c[m] > c[m][k10[m]]).sum() == 0 for m in range(16))), float(np.mean([c[m][k10[m]] for m in range(16)]))
print("AES-P1, ciphertext-load cycle, N = %d, unweighted transition counts, recovered key bytes (mean |r| of the correct key)" % N)
print("%-26s %-13s %12s %12s %12s" % ("nets", "delays", "functional", "glitches", "all"))
SETS = [("SubBytes", opk == "SubBytes"), ("ShiftRows and MixColumns", opk == "ShiftRows and MixColumns"), ("AddRoundKey", opk == "AddRoundKey"),
        ("all logic nets", np.array([S.nm[k]["cell"] != "FF" for k in keys])), ("all but SubBytes", np.array([S.nm[k]["cell"] != "FF" for k in keys]) & (opk != "SubBytes"))]
for name, m in SETS:
    for r in ("cell", "interconnect"):
        x = T[r][:, m]; F = (x % 2).sum(1); A = x.sum(1); G = A - F
        print("%-26s %-13s %12s %12s %12s" % (name, r, *["%2d (%.3f)" % rec(v) for v in (F, G, A)]))
st = T["interconnect"][:, opk == "state register"].sum(1); print("state register (control): %d (%.3f)" % rec(st))
