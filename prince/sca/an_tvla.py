#!/usr/bin/env python3
# Description: Experiment A -- per-layer leakage detection on PRINCE, N=1000
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
sys.path.insert(0, HERE)
from common_n1000 import max_t, perm_null, transition_bits      # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nperm", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    d2 = np.load(os.path.join(BUILD, "n1000_l2.npz"), allow_pickle=True)
    d3 = np.load(os.path.join(BUILD, "n1000_l3.npz"), allow_pickle=True)
    df = np.load(os.path.join(BUILD, "n1000_full.npz"), allow_pickle=True)
    assert np.array_equal(d2["pts"], d3["pts"]) and np.array_equal(d2["pts"], df["pts"]), \
        "the three annotations were run on different plaintexts"

    pts = d2["pts"].astype(np.uint64)
    N = len(pts)
    B = transition_bits(pts)

    assert np.allclose(d2["S"][:, 0], d3["S"][:, 0]), "L1 differs between annotations"

    layers = {
        "L1": ("registers, HD",            d2["S"][:, 0]),
        "L2": ("cells, cell annotation",   d2["S"][:, 1]),
        "L3": ("routing, routing annot.",  d3["S"][:, 2]),
        "L3-full": ("routing, both annot.", df["S"][:, 2]),
    }

    rng = np.random.default_rng(a.seed)
    print("=" * 74)
    print("A. LEAKAGE DETECTION -- PRINCE, N=%d, %d transition-bit partitions, "
          "%d permutations" % (N, B.shape[1], a.nperm))
    print("=" * 74)
    print("  %-9s %-26s %8s %10s %10s   %s"
          % ("layer", "what it scores", "max|t|", "null p95", "null p99", "verdict"))

    res = {}
    for name, (what, tr) in layers.items():
        obs = max_t(tr, B)
        null = perm_null(tr, B, a.nperm, rng)
        p95, p99 = np.percentile(null, [95, 99])
        res[name] = (obs, p95, p99)
        print("  %-9s %-26s %8.2f %10.2f %10.2f   %s"
              % (name, what, obs, p95, p99, "LEAKS" if obs > p95 else "no detection"))

    print()
    print("  With the L1 trace regressed out (does the layer detect on its own?)")
    l1 = layers["L1"][1]
    for name in ("L2", "L3", "L3-full"):
        tr = layers[name][1]
        beta = np.polyfit(l1, tr, 1)
        r = tr - np.polyval(beta, l1)
        obs = max_t(r, B)
        null = perm_null(r, B, a.nperm, rng)
        p95 = np.percentile(null, 95)
        print("  %-9s %-26s %8.2f %10.2f %10s   %s"
              % (name, "residual after L1", obs, p95, "",
                 "LEAKS" if obs > p95 else "no detection"))

    print()
    for name in ("L2", "L3", "L3-full"):
        tr = layers[name][1]
        rr = np.corrcoef(l1, tr)[0, 1]
        print("  r(L1, %-8s) = %+.4f   ->  L1 explains %.1f%% of its variance"
              % (name, rr, 100 * rr * rr))

    np.savez(os.path.join(HERE, "..", "results_n1000_2026-07-31", "an_tvla.npz"),
             **{k: np.array(v) for k, v in res.items()})


if __name__ == "__main__":
    main()
