#!/usr/bin/env python3
# Description: Unified N=1000 trace campaign for the PRINCE CW305 vehicle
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
from tvla_campaign import net_classes, C_REG, C_ROUTE      # noqa: E402

KEY = "0000000000000000fedcba9876543210"
T0 = 3066000            # operand-load edge, ps, common to all annotations
CYCLE = 84000           # crypt_clk period at 11.9 MHz, ps
MAXBIN = 64             # 100 ps bins retained for the glitch-width histogram

_G = {}                 # per-worker globals, built once per process


def _init(sim, conebin, conespan, powbin):
    cls = net_classes()
    order = [l.strip() for l in open(os.path.join(BUILD, "netmap_sbox1_keys.txt"))
             if l.strip()]
    _G["sim"] = sim
    _G["cls"] = cls
    _G["order"] = order
    _G["cone_ix"] = {n: i for i, n in enumerate(order)}
    _G["conebin"] = conebin
    _G["nb_c"] = conespan // conebin
    _G["powbin"] = powbin
    _G["nb_p"] = CYCLE // powbin


def _one(pt):
    cls, order = _G["cls"], _G["order"]
    cone_ix = _G["cone_ix"]
    cb, nb_c = _G["conebin"], _G["nb_c"]
    pb, nb_p = _G["powbin"], _G["nb_p"]

    fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
    os.close(fd)
    try:
        subprocess.run([_G["sim"], "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd],
                       cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        code_of, last = {}, {}
        tog = {}                      # net -> transitions inside the window
        prev_t = {}                   # net -> time of previous transition
        Xcone = np.zeros((len(order), nb_c), dtype=np.int16)
        P = np.zeros((3, nb_p), dtype=np.float64)
        Wh = np.zeros(MAXBIN, dtype=np.int64)
        cur, in_defs = 0, True

        with open(vcd) as fh:
            for line in fh:
                if in_defs:
                    ls = line.lstrip()
                    if ls.startswith("$var"):
                        p = ls.split()
                        if len(p) >= 6 and p[4] in cls:
                            code_of[p[3]] = p[4]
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
                    rel = cur - T0
                    if 0 <= rel < CYCLE:
                        tog[n] = tog.get(n, 0) + 1
                        kind, ccell = cls[n]
                        b = rel // pb
                        if kind == "reg":
                            P[0, b] += C_REG
                        else:
                            P[1, b] += ccell
                            P[2, b] += C_ROUTE
                            i = cone_ix.get(n)
                            if i is not None:
                                bc = rel // cb
                                if bc < nb_c:
                                    Xcone[i, bc] += 1
                        pt_ = prev_t.get(n)
                        if pt_ is not None:
                            g = (cur - pt_) // 100
                            if 0 <= g < MAXBIN:
                                Wh[g] += 1
                        prev_t[n] = cur
                last[n] = v
    finally:
        if os.path.exists(vcd):
            os.unlink(vcd)

    # scalar layer scores over the window
    l1 = l2 = l3 = 0.0
    for n, t in tog.items():
        kind, ccell = cls[n]
        if kind == "reg":
            l1 += (t % 2) * C_REG        # Eq. (5): a register changes at most once
        else:
            l2 += t * ccell
            l3 += t * C_ROUTE

    Tcone = np.zeros(len(order), dtype=np.int32)
    for n, i in cone_ix.items():
        Tcone[i] = tog.get(n, 0)

    return np.array([l1, l2, l3]), Tcone, Xcone, P.astype(np.float32), Wh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20260731)
    ap.add_argument("-j", "--jobs", type=int, default=12)
    ap.add_argument("--conebin", type=int, default=50)
    ap.add_argument("--conespan", type=int, default=8000)
    ap.add_argument("--powbin", type=int, default=100)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)

    nb_c = a.conespan // a.conebin
    nb_p = CYCLE // a.powbin
    print("sim=%s  n=%d  jobs=%d" % (a.sim, a.n, a.jobs))
    print("window [%d, %d) ps; cone %d bins of %d ps; power %d bins of %d ps"
          % (T0, T0 + CYCLE, nb_c, a.conebin, nb_p, a.powbin), flush=True)

    S = np.zeros((a.n, 3))
    Tc = np.zeros((a.n, 64), dtype=np.int32)
    Xc = np.zeros((a.n, 64, nb_c), dtype=np.int16)
    P = np.zeros((a.n, 3, nb_p), dtype=np.float32)
    Wh = np.zeros(MAXBIN, dtype=np.int64)

    with Pool(a.jobs, initializer=_init,
              initargs=(a.sim, a.conebin, a.conespan, a.powbin)) as pool:
        for k, (s, tc, xc, p, w) in enumerate(
                pool.imap(_one, [int(x) for x in pts], chunksize=4)):
            S[k], Tc[k], Xc[k], P[k] = s, tc, xc, p
            Wh += w
            if (k + 1) % 100 == 0:
                print("  %4d/%d" % (k + 1, a.n), flush=True)

    np.savez_compressed(a.out, S=S, Tcone=Tc, Xcone=Xc, P=P, widths=Wh,
                        pts=pts.astype(np.uint64), t0=T0, cycle=CYCLE,
                        conebin=a.conebin, powbin=a.powbin,
                        order=np.array([l.strip() for l in
                                        open(os.path.join(BUILD, "netmap_sbox1_keys.txt"))
                                        if l.strip()]), key=KEY)
    print("wrote %s" % a.out)
    print("  mean L1=%.2f  L2=%.1f  L3=%.4g" % (S[:, 0].mean(), S[:, 1].mean(), S[:, 2].mean()))
    print("  cone mean T=%.3f  cone occupied bins=%d/%d"
          % (Tc.mean(), int((Xc.sum(axis=(0, 1)) > 0).sum()), nb_c))
    print("  power occupied bins: L1=%d L2=%d L3=%d of %d"
          % tuple([int((P[:, i, :].sum(0) > 0).sum()) for i in range(3)] + [nb_p]))


if __name__ == "__main__":
    main()
