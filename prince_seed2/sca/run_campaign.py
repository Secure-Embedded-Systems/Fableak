#!/usr/bin/env python3
# Description: Trace campaign for the PRINCE CW305 vehicle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse
import os
import re
import subprocess
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")
KEYFILE = os.path.join(BUILD, "netmap_sbox1_keys.txt")
KEY = "0000000000000000fedcba9876543210"      # k0 || k1
MAXBIN = 64                                    # 100 ps bins retained for widths


def parse_vcd(path, wanted):
    code_of = {}
    times = {n: [] for n in wanted}
    last = {}
    cur = 0
    in_defs = True
    with open(path) as fh:
        for line in fh:
            if in_defs:
                ls = line.lstrip()
                if ls.startswith("$var"):
                    p = ls.split()
                    if len(p) >= 6:            # $var wire 1 <code> <name> ... $end
                        code, name = p[3], p[4]
                        if name in wanted:
                            code_of[code] = name
                elif ls.startswith("$enddefinitions"):
                    in_defs = False
                continue
            c = line[0]
            if c == "#":
                cur = int(line[1:])
                continue
            if c in "bB":
                parts = line.split()
                if len(parts) < 2:
                    continue
                val, code = parts[0][1:], parts[1]
            elif c in "01xzXZ":
                val, code = c, line[1:].strip()
            else:
                continue
            n = code_of.get(code)
            if n is None:
                continue
            v = val[-1] if val else "x"
            if v not in "01":
                last[n] = None
                continue
            if last.get(n) is not None and last[n] != v:
                times[n].append(cur)
            last[n] = v
    return times


def one_trace(sim, pt, wanted, order):
    fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
    os.close(fd)
    try:
        r = subprocess.run([sim, "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd],
                           cwd=BUILD, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL)
        m = re.search(rb"^CT=([0-9a-f]+)", r.stdout, re.M)
        ct = int(m.group(1), 16) if m else None
        times = parse_vcd(vcd, wanted)
    finally:
        if os.path.exists(vcd):
            os.unlink(vcd)

    T = np.zeros(len(order), dtype=np.int32)
    Wh = np.zeros(MAXBIN, dtype=np.int64)
    for i, n in enumerate(order):
        ts = times[n]
        T[i] = len(ts)
        for a, b in zip(ts, ts[1:]):
            g = (b - a) // 100
            if 0 <= g < MAXBIN:
                Wh[g] += 1
    return T, Wh, ct


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20260730)
    args = ap.parse_args()

    order = [l.strip() for l in open(KEYFILE) if l.strip()]
    wanted = set(order)
    rng = np.random.default_rng(args.seed)
    pts = rng.integers(0, 1 << 64, size=args.n, dtype=np.uint64)

    Ts = np.zeros((args.n, len(order)), dtype=np.int32)
    Wh = np.zeros(MAXBIN, dtype=np.int64)
    bad = 0
    for k, pt in enumerate(pts):
        T, w, ct = one_trace(args.sim, int(pt), wanted, order)
        Ts[k] = T
        Wh += w
        if ct is None:
            bad += 1
        if (k + 1) % 25 == 0:
            print("  %4d/%d  mean T=%.2f" % (k + 1, args.n, Ts[:k + 1].mean()),
                  flush=True)

    np.savez_compressed(args.out, T=Ts, widths=Wh, pts=pts.astype(np.uint64),
                        order=np.array(order), key=KEY)
    print("wrote %s  traces=%d nets=%d  mean T=%.3f  ct-failures=%d"
          % (args.out, args.n, len(order), Ts.mean(), bad))


if __name__ == "__main__":
    main()
