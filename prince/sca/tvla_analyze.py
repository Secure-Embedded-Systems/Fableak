#!/usr/bin/env python3
# Description: Per-layer leakage test on the PRINCE vehicle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import numpy as np

SBOX = [0xB, 0xF, 0x3, 0x2, 0xA, 0xC, 0x9, 0x1,
        0x6, 0x7, 0x8, 0x0, 0xE, 0x5, 0xD, 0x4]
KK = 0xfedcba9876543210


def transition_bits(pts):
    n = len(pts)
    B = np.zeros((n, 64), dtype=np.int8)
    s0 = SBOX[0]                       # every net starts from S(0) after reset
    for nb in range(16):
        v = ((pts >> np.uint64(4 * nb)) & np.uint64(0xF)).astype(np.int64)
        s = np.array(SBOX, dtype=np.int64)[v ^ ((KK >> (4 * nb)) & 0xF)]
        for j in range(4):
            B[:, 4 * nb + j] = ((s >> j) & 1) ^ ((s0 >> j) & 1)
    return B


def welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return 0.0
    va, vb = a.var(ddof=1), b.var(ddof=1)
    d = np.sqrt(va / len(a) + vb / len(b))
    return 0.0 if d == 0 else (a.mean() - b.mean()) / d


def max_t(trace, B):
    return max(abs(welch(trace[B[:, i] == 1], trace[B[:, i] == 0]))
               for i in range(B.shape[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--nperm", type=int, default=1000)
    a = ap.parse_args()

    d2 = np.load(a.files[0]); d3 = np.load(a.files[1])
    assert np.array_equal(d2["pts"], d3["pts"]), "campaigns used different plaintexts"
    pts = d2["pts"].astype(np.uint64)
    B = transition_bits(pts)
    n = len(pts)

    layers = {"L1": d2["L"][:, 0], "L2": d2["L"][:, 1], "L3": d3["L"][:, 2]}

    rng = np.random.default_rng(7)
    print("PRINCE, N=%d traces, %d transition-bit partitions, %d permutations\n"
          % (n, B.shape[1], a.nperm))
    print("  layer   max|t|   null p95   verdict")
    for name, tr in layers.items():
        obs = max_t(tr, B)
        null = np.empty(a.nperm)
        for k in range(a.nperm):
            null[k] = max_t(tr, B[rng.permutation(n)])
        p95 = np.percentile(null, 95)
        print("  %-6s  %6.2f   %7.2f    %s"
              % (name, obs, p95, "leaks" if obs > p95 else "no detection"))

    print()
    l1 = layers["L1"]
    for name in ("L2", "L3"):
        tr = layers[name]
        beta = np.polyfit(l1, tr, 1)
        res = tr - np.polyval(beta, l1)
        obs = max_t(res, B)
        null = np.empty(a.nperm)
        for k in range(a.nperm):
            null[k] = max_t(res, B[rng.permutation(n)])
        p95 = np.percentile(null, 95)
        print("  %-6s  %6.2f   %7.2f    %s  (L1 regressed out)"
              % (name, obs, p95, "leaks" if obs > p95 else "no detection"))


if __name__ == "__main__":
    main()
