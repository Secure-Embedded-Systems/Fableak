#!/usr/bin/env python3
# Description: PRINCE-P1 transitions per operation and round, functional against glitches, timing, and correlation with the CPA hypothesis
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os, sys
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PR = os.path.join(M, "prince"); sys.path.insert(0, os.path.join(PR, "sca"))
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(os.path.dirname(HERE), "results")
from common_n1000 import hyp_hw, true_key_nibbles
Z = {r: np.load(os.path.join(RES, "prince_ops_%s_n1000.npz" % r)) for r in ("l2", "l3")}; G = list(Z["l3"]["groups"]); pts = Z["l3"]["pts"]; N = len(pts)
assert (Z["l2"]["pts"] == pts).all()
kk = true_key_nibbles(); H = hyp_hw(pts)[:, np.arange(16), kk].sum(1)                     # predicted transitions of the 64 round-1 S-box outputs
ref = np.load(os.path.join(PR, "build/n1000_l3.npz")); same = (ref["pts"] == pts).all()
print("N = %d, same plaintexts as n1000_l3.npz: %s, LS0 transitions equal: %s" % (N, same, same and (ref["Tcone"].sum(1) == Z["l3"]["X"][:, G.index("LS0")].sum(1)).all()))
print("hypothesis mean %.1f sd %.2f" % (H.mean(), H.std()))
cor = lambda x: np.corrcoef(x, H)[0, 1] if x.std() > 0 else float("nan")
def agg(names): return [G.index(n) for n in names]
ROWS = [("Whitening in", ["IW"]), ("S-box, round 1", ["LS0"]), ("M-layer and key, round 1", ["LM0", "LA0"]), ("Rounds 2 to 5", ["%s%d" % (a, r) for r in range(1, 5) for a in ("LS", "LM", "LA")]),
        ("Middle rounds", ["MS", "MM", "MI"]), ("Rounds 8 to 12", ["%s%d" % (a, r) for r in range(5) for a in ("RA", "RM", "RS")]), ("Whitening out", ["FW"])]
if __name__ == "__main__":
    for r, lab in (("l2", "cell delays"), ("l3", "interconnect delays")):
        X = Z[r]["X"].astype(float); F = Z[r]["F"].astype(float); REG = Z[r]["REG"]; OT = Z[r]["OTHER"]
        print("\n%s" % lab)
        print("registers: mean toggles %.1f, r with hypothesis %+.3f, bins with activity %s" % (REG.sum(1).mean(), cor(REG.sum(1).astype(float)), np.nonzero(REG.any(0))[0].tolist()[:8]))
        print("other logic: mean transitions %.1f, r %+.3f, last active ns %d" % (OT.sum(1).mean(), cor(OT.sum(1).astype(float)), np.nonzero(OT.any(0))[0].max() + 1))
        print("%-26s %7s %7s %8s %7s %8s %6s %6s  %s" % ("group", "trans", "func", "r(func)", "glitch", "r(gl)", "first", "last", "mean per 21 ns sample"))
        for name, gs in ROWS + [(g, [g]) for g in G]:
            i = agg(gs); T = X[:, i].sum(1); f = F[:, i].sum(1); t = T.sum(1); g = t - f; act = np.nonzero(T.any(0))[0]
            print("%-26s %7.1f %7.1f %+8.3f %7.1f %+8.3f %6d %6d  %s" % (name, t.mean(), f.mean(), cor(f), g.mean(), cor(g), act.min(), act.max() + 1, np.round(T.mean(0).reshape(4, 21).sum(1), 1)))
        tot = X.sum(1); act = np.nonzero(tot.any(0))[0]; print("all groups: last transition before %d ns" % (act.max() + 1))
