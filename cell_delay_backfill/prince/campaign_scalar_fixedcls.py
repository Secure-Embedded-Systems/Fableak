#!/usr/bin/env python3
# Description: Whole-design layer scalars with the CARRY4 outputs actually tracked. tvla_campaign.net_classes() reads CARRY4
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse, os, re, subprocess, sys, tempfile
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, "..", "build"))
sys.path.insert(0, HERE)
from tvla_campaign import net_classes, C_REG, C_LUT, C_CARRY, C_ROUTE, NETLIST   # noqa
KEY = "0000000000000000fedcba9876543210"
T0, CYCLE = 3066000, 84000
_G = {}


def net_classes_fixed():
    cls = {k: v for k, v in net_classes().items() if not k.startswith("{")}
    src = open(NETLIST).read()
    carry, mux = set(), set()
    for m in re.finditer(r"\bCARRY4\b[^;]*?\)\s*(\S+)\s*\((.*?)\);", src, re.S):
        for p, v in re.findall(r"\.(O|CO)\(\{([^}]*)\}\)", m.group(2)):
            for n in (x.strip() for x in v.split(",")):
                if n and not n.startswith("1'b"):
                    cls[n] = ("comb", C_CARRY); carry.add(n)
    for m in re.finditer(r"\b(MUXF7|MUXF8)\b[^;]*?\)\s*(\S+)\s*\((.*?)\);", src, re.S):
        mo = re.search(r"\.O\(\s*([^)]*?)\s*\)", m.group(3))
        if mo: mux.add(mo.group(1))
    return cls, carry, mux


def _init(sim):
    _G["sim"] = sim
    _G["cls"], _G["carry"], _G["mux"] = net_classes_fixed()


def _one(pt):
    cls, carry, mux = _G["cls"], _G["carry"], _G["mux"]
    fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm"); os.close(fd)
    tog = {}
    try:
        subprocess.run([_G["sim"], "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd],
                       cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code_of, last, cur, in_defs = {}, {}, 0, True
        with open(vcd) as fh:
            for line in fh:
                if in_defs:
                    ls = line.lstrip()
                    if ls.startswith("$var"):
                        p = ls.split()
                        if len(p) >= 6 and p[4] in cls: code_of[p[3]] = p[4]
                    elif ls.startswith("$enddefinitions"): in_defs = False
                    continue
                c = line[0]
                if c == "#": cur = int(line[1:]); continue
                if c in "bB":
                    parts = line.split()
                    if len(parts) < 2: continue
                    val, code = parts[0][1:], parts[1]
                elif c in "01xzXZ": val, code = c, line[1:].strip()
                else: continue
                n = code_of.get(code)
                if n is None: continue
                v = val[-1] if val else "x"
                if v not in "01": last[n] = None; continue
                if last.get(n) is not None and last[n] != v and 0 <= cur - T0 < CYCLE:
                    tog[n] = tog.get(n, 0) + 1
                last[n] = v
    finally:
        if os.path.exists(vcd): os.unlink(vcd)
    l1 = l2 = l3 = 0.0; l2c = l3c = 0.0; tc = tm = 0
    for n, t in tog.items():
        kind, c = cls[n]
        if kind == "reg": l1 += (t % 2) * C_REG
        else:
            if n in carry: l2c += t * c; l3c += t * C_ROUTE; tc += t
            else: l2 += t * c; l3 += t * C_ROUTE
            if n in mux: tm += t
    return np.array([l1, l2, l3, l2 + l2c, l3 + l3c, tc, tm])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=1000); ap.add_argument("--seed", type=int, default=20260731)
    ap.add_argument("-j", "--jobs", type=int, default=12)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed); pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)
    cls, carry, mux = net_classes_fixed()
    print("classified %d nets; CARRY4 outputs %d; MUXF7/8 outputs %d" % (len(cls), len(carry), len(mux)), flush=True)
    with Pool(a.jobs, initializer=_init, initargs=(a.sim,)) as pool:
        R = np.stack(pool.map(_one, [int(x) for x in pts], chunksize=4))
    np.savez_compressed(a.out, R=R, pts=pts, cols=np.array(["L1", "L2_paper", "L3_paper", "L2_with_carry", "L3_with_carry", "carry_toggles", "mux_toggles"]))
    print("wrote", a.out, " means:", dict(zip(["L1", "L2", "L3", "L2c", "L3c", "Tcarry", "Tmux"], R.mean(0).round(3))))


if __name__ == "__main__":
    main()
