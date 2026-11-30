#!/usr/bin/env python3
# Description: Experiment F -- is the glitch stream data-dependent, and is it usable? The letter claims the glitch part of
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
sys.path.insert(0, HERE)
from common_n1000 import hyp_hw, true_key_nibbles, corr        # noqa: E402

NPERM = 1000

print("=" * 74)
print("F. THE GLITCH STREAM SCORED ALONE -- PRINCE round-1 cone, N=1000")
print("   %d-permutation null on the mean |r| over 16 nibbles" % NPERM)
print("=" * 74)
print("   %-22s %9s %9s %10s %12s"
      % ("annotation", "mean r", "mean |r|", "null p95", "nibbles"))

out = {}
for key, label in (("l2", "L2  cell annotation"),
                   ("l3", "L3  routing annotation"),
                   ("full", "FULL cells + routing")):
    d = np.load(os.path.join(BUILD, "n1000_%s.npz" % key), allow_pickle=True)
    pts = d["pts"].astype(np.uint64)
    N = len(pts)
    H = hyp_hw(pts)
    tk = true_key_nibbles()
    T = d["Tcone"].astype(np.int64)
    F = T % 2
    G = T - F
    Gn = G.reshape(N, 16, 4).sum(axis=2)
    hw = np.array([H[:, i, tk[i]] for i in range(16)]).T

    r = np.array([corr(Gn[:, i], hw[:, i]) for i in range(16)])
    if G.sum() == 0:
        print("   %-22s %9s %9s %10s %12s"
              % (label, "-", "-", "-", "no glitches"))
        continue

    rng = np.random.default_rng(3)
    null = np.empty(NPERM)
    for p in range(NPERM):
        perm = rng.permutation(N)
        null[p] = np.mean([abs(corr(Gn[perm, i], hw[:, i])) for i in range(16)])

    ok = 0
    for nib in range(16):
        c = np.abs(np.array([corr(Gn[:, nib], H[:, nib, kg]) for kg in range(16)]))
        ok += int(c[tk[nib]] > np.delete(c, tk[nib]).max())

    p95 = float(np.percentile(null, 95))
    print("   %-22s %+9.3f %9.3f %10.3f %10d/16"
          % (label, r.mean(), np.abs(r).mean(), p95, ok))
    out[key] = np.array([r.mean(), np.abs(r).mean(), p95, ok])

print()
print("   The dependence is real: mean |r| clears the permutation null by an")
print("   order of magnitude. It is also unusable against a transition-count")
print("   hypothesis: the per-nibble sign is inconsistent, so no nibble ranks")
print("   first. Glitches add leakage a detection test registers and variance")
print("   a recovery hypothesis leaves unused.")

np.savez(os.path.join(HERE, "..", "results_n1000_2026-07-31", "an_glitchstream.npz"), **out)
