#!/usr/bin/env python3
# Description: split the transitions of each AES operation into functional transitions and glitches, and correlate each with the state-register Hamming distance
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import glob, os, sys, io, contextlib, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()): import stage_timing_lastround as S
keys = sorted(S.nm); opk = np.array([S.op(k) for k in keys]); LOG = ["SubBytes", "ShiftRows and MixColumns", "AddRoundKey", "key schedule"]
C = 11; HD = []; R = {(r, o, q): [] for r in "23" for o in LOG for q in "FG"}
for f in sorted(glob.glob(os.path.join(S.M, "measured_vs_model/data/rounds/r*.npz"))):
    if f.endswith(".tmp.npz"): continue
    d = np.load(f, allow_pickle=True); HD.append(d["T3"][C, opk == "state register"].sum())
    for r in "23":
        T = d["T" + r][C]
        for o in LOG:
            t = T[opk == o]; F = (t % 2).sum(); R[(r, o, "F")].append(F); R[(r, o, "G")].append(t.sum() - F)
HD = np.array(HD, float); print("N=%d, state-register HD mean %.1f sd %.2f" % (len(HD), HD.mean(), HD.std()))
print("%-26s %-12s %9s %7s %9s | %9s %7s %9s" % ("operation", "delays", "func mean", "sd", "r with HD", "glitch mean", "sd", "r with HD"))
for o in LOG:
    for r, n in (("2", "cell"), ("3", "interconnect")):
        a = np.array(R[(r, o, "F")], float); g = np.array(R[(r, o, "G")], float)
        c = lambda x: np.corrcoef(x, HD)[0, 1] if x.std() > 0 else float("nan")
        print("%-26s %-12s %9.1f %7.2f %+9.3f | %9.1f %7.2f %+9.3f" % (o, n, a.mean(), a.std(), c(a), g.mean(), g.std(), c(g)))
for r, n in (("2", "cell"), ("3", "interconnect")):
    F = sum(np.array(R[(r, o, "F")], float) for o in LOG); G = sum(np.array(R[(r, o, "G")], float) for o in LOG)
    print("all four, %-12s functional r with HD %+.3f, glitches r with HD %+.3f, total r %+.3f" % (n, np.corrcoef(F, HD)[0, 1], np.corrcoef(G, HD)[0, 1], np.corrcoef(F + G, HD)[0, 1]))
