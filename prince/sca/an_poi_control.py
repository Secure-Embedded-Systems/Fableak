#!/usr/bin/env python3
# Description: Is the PRINCE L1 detection key leakage, or the plaintext in disguise? L1 here is the operand registers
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
from common_n1000 import welch_all, SBOX, S0                   # noqa: E402

KEY = "0000000000000000fedcba9876543210"
KK_TRUE = 0xfedcba9876543210
T0, CYCLE = 3066000, 84000
C_REG, C_LUT, C_ROUTE = 2.7419, 1.0, 7536.0
_G = {}


def _init(sim, nets):
    _G.update(sim=sim, want=set(nets), ix={n: i for i, n in enumerate(nets)})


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


def bits_for(pts, kk):
    n = len(pts)
    B = np.zeros((n, 64), dtype=np.int8)
    sb = np.array(SBOX, dtype=np.int64)
    for nb in range(16):
        v = ((pts >> np.uint64(4 * nb)) & np.uint64(0xF)).astype(np.int64)
        s = sb[v ^ ((kk >> (4 * nb)) & 0xF)]
        for j in range(4):
            B[:, 4 * nb + j] = ((s >> j) & 1) ^ ((S0 >> j) & 1)
    return B.astype(float)


def test(x, B, nperm, rng):
    obs = welch_all(x, B).max()
    null = np.array([welch_all(x[rng.permutation(len(x))], B).max()
                     for _ in range(nperm)])
    return obs, float(np.percentile(null, 95))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--nperm", type=int, default=500)
    ap.add_argument("-j", "--jobs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=20260803)
    a = ap.parse_args()

    l1 = [l.strip() for l in open(os.path.join(BUILD, "poi_l1.txt")) if l.strip()]
    l23 = [l.strip() for l in open(os.path.join(BUILD, "poi_l23.txt")) if l.strip()]
    nets = l1 + l23
    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)
    with Pool(a.jobs, initializer=_init, initargs=("./cvcsim_l2", nets)) as pool:
        T = np.stack(pool.map(_one, [int(x) for x in pts], chunksize=8)).astype(float)
    np.savez_compressed(os.path.join(BUILD, "poi_control.npz"), T=T, pts=pts)

    n1 = len(l1)
    L1 = T[:, :n1].sum(1) * C_REG
    L2 = T[:, n1:].sum(1) * C_LUT
    hwpt = np.array([bin(int(p)).count("1") for p in pts], dtype=float)
    print("N=%d.  r(L1, HW(plaintext)) = %.4f" %
          (a.n, float(np.corrcoef(L1, hwpt)[0, 1])))

    rr = np.random.default_rng(5)
    Btrue = bits_for(pts, KK_TRUE)
    wrong = [KK_TRUE ^ 0x1, KK_TRUE ^ 0xffffffffffffffff, 0x0123456789abcdef]
    print("\n%-22s %10s %10s   %s" % ("partition", "L1 max|t|", "null p95", "verdict"))
    o, p = test(L1, Btrue, a.nperm, rr)
    print("%-22s %10.2f %10.2f   %s" % ("correct key", o, p,
                                        "LEAKS" if o > p else "no detection"))
    for i, kk in enumerate(wrong):
        Bw = bits_for(pts, kk)
        o, p = test(L1, Bw, a.nperm, rr)
        print("%-22s %10.2f %10.2f   %s" % ("wrong key %d" % (i + 1), o, p,
                                            "LEAKS" if o > p else "no detection"))
    print("\nIf a wrong key detects as strongly as the right one, L1 is tracking the")
    print("plaintext, not the secret.\n")

    print("%-22s %10s %10s   %s" % ("HW(pt) regressed out", "max|t|", "null p95", ""))
    for name, x in (("L1 registers", L1), ("L2 LUT cells", L2)):
        res = x - np.polyval(np.polyfit(hwpt, x, 1), hwpt)
        if res.std() < 1e-12:
            print("%-22s %10s %10s   fully explained by HW(pt)" % (name, "-", "-"))
            continue
        o, p = test(res, Btrue, a.nperm, rr)
        print("%-22s %10.2f %10.2f   %s" % (name, o, p,
                                            "LEAKS" if o > p else "no detection"))


if __name__ == "__main__":
    main()
