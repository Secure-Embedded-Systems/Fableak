#!/usr/bin/env python3
# Description: Experiment B -- correlation power analysis on PRINCE, N=1000
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
RES = os.path.abspath(os.path.join(HERE, "..", "results_n1000_2026-07-31"))
sys.path.insert(0, HERE)
from common_n1000 import (hyp_hw, true_key_nibbles, cpa_nibbles,      # noqa: E402
                          corr_matrix, corr)

ETAS = [0.0, 0.25, 0.5, 0.637, 0.7, 0.85, 0.908, 1.0]
ANN = [("l2", "L2  cell annotation"),
       ("l3", "L3  routing annotation"),
       ("full", "FULL cells + routing")]


def ranks_of(traces, H, tk):
    A = np.asarray(traces, float)
    if A.ndim == 1:
        A = A[:, None]
    C = np.abs(corr_matrix(A, H.reshape(len(A), 256))).reshape(A.shape[1], 16, 16)[0]
    return np.array([int((C[nib] > C[nib, tk[nib]]).sum()) for nib in range(16)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nperm", type=int, default=200)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()

    d = {k: np.load(os.path.join(BUILD, "n1000_%s.npz" % k), allow_pickle=True)
         for k, _ in ANN}
    pts = d["l3"]["pts"].astype(np.uint64)
    N = len(pts)
    H = hyp_hw(pts)
    tk = true_key_nibbles()

    print("=" * 74)
    print("B. RECOVERY (CPA) -- PRINCE round-1, k0^k1, N=%d, 16 nibbles x 16 guesses" % N)
    print("   chance level is 1/16 nibbles at rank one")
    print("=" * 74)

    print("\nB1. Round-1 cone (64 nets), E = F + eta*G")
    print("    %-22s %s" % ("annotation", "  ".join("%5.3f" % e for e in ETAS)))
    curves = {}
    for key, label in ANN:
        T = d[key]["Tcone"].astype(np.int64)
        F = T % 2
        G = T - F
        row = []
        for e in ETAS:
            E = (F + e * G).reshape(N, 16, 4).sum(axis=2)
            ok = 0
            for nib in range(16):
                c = np.abs(np.array([corr(E[:, nib], H[:, nib, kg]) for kg in range(16)]))
                ok += int(c[tk[nib]] > np.delete(c, tk[nib]).max())
            row.append(ok)
        curves[key] = row
        print("    %-22s %s" % (label, "  ".join("%5d" % v for v in row)))
    print("    %-22s %s" % ("(nibbles of 16)", ""))

    # activity decomposition, for the same nets
    print("\n    activity decomposition of the cone")
    print("    %-22s %8s %8s %8s %8s" % ("annotation", "T/F", "G/T", "r(T,HW)", "r(G,HW)"))
    for key, label in ANN:
        T = d[key]["Tcone"].astype(np.int64)
        F = T % 2
        G = T - F
        Tn = T.reshape(N, 16, 4).sum(2)
        Fn = F.reshape(N, 16, 4).sum(2)
        Gn = G.reshape(N, 16, 4).sum(2)
        hw = np.array([H[:, nib, tk[nib]] for nib in range(16)]).T
        rT = np.mean([corr(Tn[:, i], hw[:, i]) for i in range(16)])
        rG = np.mean([corr(Gn[:, i], hw[:, i]) for i in range(16)])
        print("    %-22s %8.3f %8.3f %+8.3f %+8.3f"
              % (label, T.sum() / max(F.sum(), 1), G.sum() / max(T.sum(), 1), rT, rG))

    # ---- B2: whole-design layer scalars -------------------------------------
    print("\nB2. Whole-design layer scalar (one power number per trace)")
    print("    the same quantity the detection test scored")
    print("    %-26s %10s %12s %12s" % ("layer", "nibbles", "mean |r| true", "perm null"))
    rng = np.random.default_rng(a.seed)
    scal = [("L1  registers", d["l2"]["S"][:, 0]),
            ("L2  cells (cell annot.)", d["l2"]["S"][:, 1]),
            ("L3  routing (rout. annot.)", d["l3"]["S"][:, 2]),
            ("L3  routing (full annot.)", d["full"]["S"][:, 2])]
    for label, tr in scal:
        ok = 0
        rs = []
        for nib in range(16):
            c = np.abs(np.array([corr(tr, H[:, nib, kg]) for kg in range(16)]))
            ok += int(c[tk[nib]] > np.delete(c, tk[nib]).max())
            rs.append(c[tk[nib]])
        # permutation null on the number of nibbles recovered
        nullrec = np.empty(a.nperm, dtype=int)
        for p in range(a.nperm):
            trp = tr[rng.permutation(N)]
            o = 0
            for nib in range(16):
                c = np.abs(np.array([corr(trp, H[:, nib, kg]) for kg in range(16)]))
                o += int(c[tk[nib]] > np.delete(c, tk[nib]).max())
            nullrec[p] = o
        print("    %-26s %6d/16 %12.4f %8.2f (p95 %d)"
              % (label, ok, np.mean(rs), nullrec.mean(), np.percentile(nullrec, 95)))

    np.savez(os.path.join(RES, "an_cpa.npz"), etas=np.array(ETAS),
             **{("cone_" + k): np.array(v) for k, v in curves.items()})
    print("\n    wrote an_cpa.npz")


if __name__ == "__main__":
    main()
