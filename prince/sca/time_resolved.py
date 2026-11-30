#!/usr/bin/env python3
# Description: Time-resolved leakage across one clock cycle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")
sys.path.insert(0, HERE)
from run_campaign import parse_vcd                      # noqa: E402
from analyze_glitch import KK, hyp_bits, corr           # noqa: E402

KEY = "0000000000000000fedcba9876543210"



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--bin", type=int, default=50, help="bin width in ps")
    ap.add_argument("--span", type=int, default=4000, help="window length in ps")
    ap.add_argument("--out", default="timeres.npz")
    ap.add_argument("--sim", default="./cvcsim_full")
    ap.add_argument("--seed", type=int, default=20260731)
    a = ap.parse_args()

    order = [l.strip() for l in open(os.path.join(BUILD, "netmap_sbox1_keys.txt")) if l.strip()]
    wanted = set(order)
    nb = a.span // a.bin
    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)

    def run(pt):
        fd, v = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
        os.close(fd)
        try:
            subprocess.run([a.sim, "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % v],
                           cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return parse_vcd(v, wanted)
        finally:
            if os.path.exists(v):
                os.unlink(v)

    t0 = min(min(ts) for ts in run(int(pts[0])).values() if ts)
    t0 -= 200                                   # a little headroom before the first edge
    print("time origin %d ps, %d bins of %d ps" % (t0, nb, a.bin), flush=True)

    X = np.zeros((a.n, 64, nb), dtype=np.int16)
    for k, pt in enumerate(pts):
        times = run(int(pt))
        for i, net in enumerate(order):
            for t in times[net]:
                b = (t - t0) // a.bin
                if 0 <= b < nb:
                    X[k, i, b] += 1
        if (k + 1) % 50 == 0:
            print("  %4d/%d" % (k + 1, a.n), flush=True)

    np.savez_compressed(a.out, X=X, pts=pts.astype(np.uint64), t0=t0, binps=a.bin)

    # ---- per-bin key search --------------------------------------------------
    print("\n  bin   time      activity   r(correct key)   nibbles at rank 1")
    best = (0, -1, 0)
    for b in range(nb):
        Xb = X[:, :, b].astype(float)
        if Xb.sum() == 0:
            continue
        Xn = Xb.reshape(a.n, 16, 4).sum(2)
        rs, ok = [], 0
        for nib in range(16):
            sc = [abs(corr(Xn[:, nib], hyp_bits(pts, nib, kg).sum(1))) for kg in range(16)]
            sc = np.array(sc)
            tk = (KK >> (4 * nib)) & 0xF
            rs.append(sc[tk])
            others = np.delete(sc, tk)
            ok += int(sc[tk] > others.max())
        r = float(np.mean(rs))
        print("  %3d   %5d ps   %8.0f   %+.3f            %2d/16"
              % (b, b * a.bin, Xb.sum(), r, ok))
        if ok > best[2] or (ok == best[2] and r > best[1]):
            best = (b, r, ok)
    print("\n  strongest bin: %d ps, r=%+.3f, %d/16 nibbles"
          % (best[0] * a.bin, best[1], best[2]))


if __name__ == "__main__":
    main()
