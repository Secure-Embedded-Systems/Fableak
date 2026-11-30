#!/usr/bin/env python3
# Description: TVLA on the PRINCE points of interest marked in the annotated FASM
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
sys.path.insert(0, HERE)
from common_n1000 import welch_all, transition_bits            # noqa: E402

KEY = "0000000000000000fedcba9876543210"
T0, CYCLE = 3066000, 84000
C_REG, C_LUT, C_ROUTE = 2.7419, 1.0, 7536.0
_G = {}


def _init(sim, l1, l23):
    _G.update(sim=sim, want=set(l1) | set(l23),
              l1=l1, l23=l23,
              ix={n: i for i, n in enumerate(l1 + l23)})


def _one(pt):
    ix, want = _G["ix"], _G["want"]
    T = np.zeros(len(ix), dtype=np.int32)
    fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
    os.close(fd)
    try:
        subprocess.run([_G["sim"], "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd],
                       cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code, last = {}, {}
        cur, in_defs = 0, True
        with open(vcd) as fh:
            for line in fh:
                if in_defs:
                    ls = line.lstrip()
                    if ls.startswith("$var"):
                        p = ls.split()
                        if len(p) >= 6 and p[4] in want:
                            code[p[3]] = p[4]
                    elif ls.startswith("$enddefinitions"):
                        in_defs = False
                    continue
                c = line[0]
                if c == "#":
                    cur = int(line[1:]); continue
                if c in "bB":
                    q = line.split()
                    if len(q) < 2:
                        continue
                    val, cd = q[0][1:], q[1]
                elif c in "01xzXZ":
                    val, cd = c, line[1:].strip()
                else:
                    continue
                n = code.get(cd)
                if n is None:
                    continue
                v = val[-1] if val else "x"
                if v not in "01":
                    last[n] = None; continue
                if last.get(n) is not None and last[n] != v:
                    if 0 <= cur - T0 < CYCLE:
                        T[ix[n]] += 1
                last[n] = v
    finally:
        if os.path.exists(vcd):
            os.unlink(vcd)
    return T


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--nperm", type=int, default=500)
    ap.add_argument("-j", "--jobs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=20260803)
    a = ap.parse_args()

    l1 = [l.strip() for l in open(os.path.join(BUILD, "poi_l1.txt")) if l.strip()]
    l23 = [l.strip() for l in open(os.path.join(BUILD, "poi_l23.txt")) if l.strip()]
    print("points of interest from the annotated FASM:")
    print("   L1 registers %d, L2/L3 S-box output tables %d" % (len(l1), len(l23)))

    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)
    res = {}
    for tag, sim in (("cell", "./cvcsim_l2"), ("routing", "./cvcsim_l3")):
        with Pool(a.jobs, initializer=_init, initargs=(sim, l1, l23)) as pool:
            T = np.stack(pool.map(_one, [int(x) for x in pts], chunksize=8))
        res[tag] = T.astype(float)
        print("   %s annotation: mean toggles L1 %.2f, S-box nets %.2f"
              % (tag, T[:, :len(l1)].sum(1).mean(), T[:, len(l1):].sum(1).mean()))

    B = transition_bits(pts)
    n1 = len(l1)
    lay = (("L1 registers", res["cell"][:, :n1].sum(1) * C_REG),
           ("L2 LUT cells", res["cell"][:, n1:].sum(1) * C_LUT),
           ("L3 route", res["routing"][:, n1:].sum(1) * C_ROUTE))
    rr = np.random.default_rng(3)
    print("\nTVLA, 64 round-1 S-box transition-bit partitions, %d permutations, N=%d"
          % (a.nperm, a.n))
    print("   %-16s %8s %10s   %s" % ("layer", "max|t|", "null p95", "verdict"))
    for name, x in lay:
        if x.std() == 0:
            print("   %-16s %8s %10s   constant, no variance" % (name, "-", "-"))
            continue
        obs = welch_all(x, B).max()
        null = np.array([welch_all(x[rr.permutation(a.n)], B).max()
                         for _ in range(a.nperm)])
        p95 = float(np.percentile(null, 95))
        print("   %-16s %8.2f %10.2f   %s"
              % (name, obs, p95, "LEAKS" if obs > p95 else "no detection"))


if __name__ == "__main__":
    main()
