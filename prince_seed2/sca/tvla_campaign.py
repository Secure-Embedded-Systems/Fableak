#!/usr/bin/env python3
# Description: Per-layer leakage test on the PRINCE vehicle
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
NETLIST = os.path.join(BUILD, "prince_cw305_phys.v")
KEY = "0000000000000000fedcba9876543210"

C_REG, C_LUT, C_CARRY, C_ROUTE = 2.7419, 1.0, 2.9251, 7536.0


def net_classes():
    src = open(NETLIST).read()
    cls = {}
    pat = re.compile(r"\)\s*(\S+)\s*\((.*?)\);", re.S)
    for m in re.finditer(r"(LUT6_2|FDRE|FDSE|CARRY4|MUXF7|MUXF8)\s*#?\(?", src):
        pass
    # walk instances: <TYPE> [#(...)] <name> ( ... );
    inst = re.compile(r"\b(LUT6_2|FDRE|FDSE|CARRY4|MUXF7|MUXF8)\b[^;]*?\)\s*(\S+)\s*\((.*?)\);", re.S)
    for m in inst.finditer(src):
        typ, body = m.group(1), m.group(3)
        ports = dict(re.findall(r"\.([A-Z0-9]+)\(\s*([^)]*?)\s*\)", body))
        if typ in ("FDRE", "FDSE"):
            q = ports.get("Q")
            if q and not q.startswith("1'b"):
                cls[q] = ("reg", C_REG)
        elif typ == "LUT6_2":
            for p in ("O5", "O6"):
                nn = ports.get(p)
                if nn and not nn.startswith("1'b"):
                    cls[nn] = ("comb", C_LUT)
        elif typ == "CARRY4":
            for p, v in ports.items():
                if p.startswith("O") or p.startswith("CO"):
                    if v and not v.startswith("1'b"):
                        cls[v] = ("comb", C_CARRY)
        else:                                   # MUXF7 / MUXF8
            nn = ports.get("O")
            if nn and not nn.startswith("1'b"):
                cls[nn] = ("comb", C_LUT)
    return cls


def parse(path, cls):
    code_of, last = {}, {}
    tog = {}
    in_defs = True
    with open(path) as fh:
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
                tog[n] = tog.get(n, 0) + 1
            last[n] = v
    l1 = l2 = l3 = 0.0
    for n, t in tog.items():
        kind, c = cls[n]
        if kind == "reg":
            l1 += (t % 2) * C_REG          # a register changes at most once: HD
        else:
            l2 += t * c
            l3 += t * C_ROUTE
    return l1, l2, l3


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=20260731)
    a = ap.parse_args()

    cls = net_classes()
    nreg = sum(1 for v in cls.values() if v[0] == "reg")
    print("classified %d nets: %d register, %d combinational"
          % (len(cls), nreg, len(cls) - nreg), flush=True)

    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)
    L = np.zeros((a.n, 3))
    for k, pt in enumerate(pts):
        fd, v = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
        os.close(fd)
        try:
            subprocess.run([a.sim, "+pt=%016x" % int(pt), "+key=%s" % KEY, "+vcd=%s" % v],
                           cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            L[k] = parse(v, cls)
        finally:
            if os.path.exists(v):
                os.unlink(v)          # the VCD never outlives its trace
        if (k + 1) % 50 == 0:
            print("  %4d/%d" % (k + 1, a.n), flush=True)
    np.savez_compressed(a.out, L=L, pts=pts.astype(np.uint64))
    print("wrote %s  mean L1=%.1f L2=%.1f L3=%.3g" % (a.out, L[:, 0].mean(), L[:, 1].mean(), L[:, 2].mean()))


if __name__ == "__main__":
    main()
