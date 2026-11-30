#!/usr/bin/env python3
# Description: Experiment C -- time-resolved CPA inside one clock cycle, PRINCE, N=1000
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
from common_n1000 import hyp_hw, true_key_nibbles, corr_matrix, corr   # noqa: E402

ANN = [("l2", "cell annotation"), ("l3", "routing annotation"),
       ("full", "cells + routing")]
LAYER = ["L1 registers", "L2 cells", "L3 routing"]


def per_bin_cone(X, H, tk):
    N, _, nb = X.shape
    Xn = X.reshape(N, 16, 4, nb).sum(axis=2).astype(float)      # (N,16,nb)
    rec = np.zeros(nb, dtype=int)
    rcor = np.zeros(nb)
    for nib in range(16):
        C = np.abs(corr_matrix(Xn[:, nib, :], H[:, nib, :]))     # (nb,16)
        rt = C[:, tk[nib]]
        other = np.delete(C, tk[nib], axis=1).max(axis=1)
        rec += (rt > other).astype(int)
        rcor += rt
    return rec, rcor / 16.0


def per_bin_layer(P, H, tk):
    N, nb = P.shape
    C = np.abs(corr_matrix(P.astype(float), H.reshape(N, 256))).reshape(nb, 16, 16)
    rec = np.zeros(nb, dtype=int)
    rcor = np.zeros(nb)
    for nib in range(16):
        c = C[:, nib, :]
        rt = c[:, tk[nib]]
        other = np.delete(c, tk[nib], axis=1).max(axis=1)
        rec += (rt > other).astype(int)
        rcor += rt
    return rec, rcor / 16.0


def main():
    argparse.ArgumentParser().parse_args()
    d = {k: np.load(os.path.join(BUILD, "n1000_%s.npz" % k), allow_pickle=True)
         for k, _ in ANN}
    pts = d["l3"]["pts"].astype(np.uint64)
    N = len(pts)
    H = hyp_hw(pts)
    tk = true_key_nibbles()
    cb = int(d["l3"]["conebin"])
    pb = int(d["l3"]["powbin"])

    print("=" * 78)
    print("C. TIME-RESOLVED CPA INSIDE ONE CLOCK CYCLE -- PRINCE, N=%d" % N)
    print("   window [0, 84000) ps after the operand-load edge at 3066000 ps")
    print("   cone bins %d ps, layer-power bins %d ps; chance is 1/16 nibbles" % (cb, pb))
    print("=" * 78)

    out = {}

    # ---------------- C1: the round-1 cone --------------------------------
    print("\nC1. Round-1 cone (64 nets), %d ps bins" % cb)
    for key, label in ANN:
        X = d[key]["Xcone"].astype(np.int64)
        act = X.sum(axis=(0, 1))
        rec, rc = per_bin_cone(X, H, tk)
        occ = np.where(act > 0)[0]
        out["cone_rec_" + key] = rec
        out["cone_act_" + key] = act
        out["cone_r_" + key] = rc
        print("\n  %s -- %d occupied bins, span %d..%d ps"
              % (label, len(occ), occ[0] * cb if len(occ) else -1,
                 occ[-1] * cb if len(occ) else -1))
        print("    %6s %10s %10s %8s" % ("t(ps)", "activity", "r(correct)", "nibbles"))
        top = sorted(occ, key=lambda b: -act[b])[:8]
        for b in sorted(top):
            print("    %6d %10d %10.3f %6d/16" % (b * cb, act[b], rc[b], rec[b]))
        Xn_tot = X.reshape(N, 16, 4, X.shape[2]).sum(axis=(2, 3)).astype(float)
        summed = 0
        for nib in range(16):
            c = np.abs(np.array([corr(Xn_tot[:, nib], H[:, nib, kg]) for kg in range(16)]))
            summed += int(c[tk[nib]] > np.delete(c, tk[nib]).max())
        print("    best single bin: %d ps with %d/16 nibbles;  all bins summed: %d/16"
              % (int(np.argmax(rec)) * cb, rec.max(), summed))

    # ---------------- C2: whole-design per-layer power traces --------------
    print("\n\nC2. Whole-design per-layer power trace, %d ps bins, %d bins per cycle"
          % (pb, d["l3"]["P"].shape[2]))
    print("    every net contributes to every sample; the attacker sees only the sum")
    for key, label in ANN:
        P = d[key]["P"].astype(np.float64)                       # (N,3,nb)
        print("\n  %s" % label)
        print("    %-14s %8s %10s %10s %10s %9s"
              % ("layer", "occ.bins", "peak t", "peak |r|", "best bin", "max nibbles"))
        for li in range(3):
            Pl = P[:, li, :]
            act = Pl.sum(axis=0)
            occ = int((act > 0).sum())
            if occ == 0:
                print("    %-14s %8d %10s %10s %10s %9s"
                      % (LAYER[li], 0, "-", "-", "-", "-"))
                continue
            rec, rc = per_bin_layer(Pl, H, tk)
            bpk = int(np.argmax(rc))
            brec = int(np.argmax(rec))
            out["lay_rec_%s_%d" % (key, li)] = rec
            out["lay_act_%s_%d" % (key, li)] = act
            out["lay_r_%s_%d" % (key, li)] = rc
            print("    %-14s %8d %8d ps %10.4f %8d ps %7d/16"
                  % (LAYER[li], occ, bpk * pb, rc[bpk], brec * pb, rec[brec]))

    print("\n\nC3. Does leakage decay through the cycle? (routing annotation, L3 power)")
    P = d["l3"]["P"][:, 2, :].astype(np.float64)
    rec, rc = per_bin_layer(P, H, tk)
    act = P.sum(axis=0)
    m = act > 0
    t = np.arange(len(act)) * pb
    print("    occupied bins: %d, spanning %d..%d ps" % (m.sum(), t[m][0], t[m][-1]))
    print("    r(bin |r|, bin time)     = %+.3f" % corr(t[m], rc[m]))
    print("    r(bin |r|, bin activity) = %+.3f" % corr(act[m], rc[m]))
    early = rc[m & (t < 7000)]
    late = rc[m & (t > 18000)]
    print("    mean |r| before  7000 ps : %.4f  (%d bins)" % (early.mean(), len(early)))
    print("    mean |r| after  18000 ps : %.4f  (%d bins)" % (late.mean(), len(late)))
    print("    best single bin recovers %d/16 nibbles" % rec.max())

    print("\n    on the round-1 cone instead (routing annotation), the letter's scope:")
    Xc = d["l3"]["Xcone"].astype(np.int64)
    recc, rcc = per_bin_cone(Xc, H, tk)
    actc = Xc.sum(axis=(0, 1))
    mc = actc > 0
    tc = np.arange(len(actc)) * cb
    print("      r(bin |r|, bin time)     = %+.3f" % corr(tc[mc], rcc[mc]))
    print("      r(bin |r|, bin activity) = %+.3f" % corr(actc[mc], rcc[mc]))
    e = rcc[mc & (tc < 700)]
    l = rcc[mc & (tc > 1800)]
    print("      mean |r| before  700 ps : %.4f  (%d bins)" % (e.mean(), len(e)))
    print("      mean |r| after  1800 ps : %.4f  (%d bins)" % (l.mean(), len(l)))
    print("      best single bin recovers %d/16 nibbles" % recc.max())

    print("\n\nC4. Do the L2 and L3 load factors separate the layers?")
    print("    Within one annotation the two weight the same combinational nets:")
    print("    L2 by the cell factor (1.0 lookup table, 2.9251 carry chain) and")
    print("    L3 by one routing constant. The design is 2241 lookup tables and")
    print("    22 carry chains, so the cell factor is near-constant too.")
    for key, label in ANN:
        P = d[key]["P"].astype(np.float64)
        a2, a3 = P[:, 1, :].ravel(), P[:, 2, :].ravel()
        s2 = d[key]["S"][:, 1]
        s3 = d[key]["S"][:, 2]
        print("    %-20s r(P_L2, P_L3) = %+.6f    r(S_L2, S_L3) = %+.6f"
              % (label, corr(a2, a3), corr(s2, s3)))
    print("    A correlation of one means the load factor cannot separate them on")
    print("    this vehicle; only the delay annotation can.")

    np.savez_compressed(os.path.join(RES, "an_timeres.npz"), **out)
    print("\n    wrote an_timeres.npz")


if __name__ == "__main__":
    main()
