#!/usr/bin/env python3
# Description: PRINCE-P2 simulation campaign that records the transitions of every logic cell group per 1 ns bin and of every net per trace
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import argparse, json, os, re, subprocess, sys, tempfile
from multiprocessing import Pool
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PR = os.path.join(M, "prince_seed2"); BUILD = os.path.join(PR, "build")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(os.path.dirname(HERE), "results")
sys.path.insert(0, os.path.join(PR, "sca"))
KEY = "0000000000000000fedcba9876543210"; T0 = 3066000; CYCLE = 84000; BIN = 1000; NB = CYCLE // BIN
GROUPS = ["IW"] + ["%s%d" % (a, r) for r in range(5) for a in ("LS", "LM", "LA")] + ["MS", "MM", "MI"] + ["%s%d" % (a, r) for r in range(5) for a in ("RA", "RM", "RS")] + ["FW"]
def group_map():                                                      # VCD net name -> group index, from the logical cell names
    cells = json.load(open(os.path.join(BUILD, "prince_cw305_routed.json")))["modules"]["top"]["cells"]
    src = open(os.path.join(BUILD, "prince_cw305_phys.v")).read(); inst = {}
    for m in re.finditer(r"\)\s*(\S*(SLICE_X\d+Y\d+)_([A-D])LUT)\s*\((.*?)\);", src, re.S):
        inst[(m.group(2), m.group(3))] = dict(re.findall(r"\.(O5|O6)\(\s*([^)]*?)\s*\)", m.group(4)))
    out = {}
    for name, c in cells.items():
        bel = c.get("attributes", {}).get("NEXTPNR_BEL", ""); base = name.rsplit(".", 1)[-1]
        m = re.match(r"(IW|FW|MS_|MM_|MI_|[LR][SMA]\d_)(\d+)$", base)
        if "u_plcore" not in name or not m or "SLICE_" not in bel: continue
        site, belword = bel.rsplit("/", 1); net = inst.get((site, belword[0]), {}).get("O6" if "6LUT" in belword else "O5")
        if net and not net.startswith("1'b"): out[net] = GROUPS.index(m.group(1).rstrip("_")); LOGICAL[net] = base
    return out
_G = {}; LOGICAL = {}
def _init(sim):
    from tvla_campaign import net_classes
    _G["sim"] = sim; _G["grp"] = group_map(); _G["cls"] = net_classes(); _G["ix"] = {n: i for i, n in enumerate(sorted(_G["grp"]))}
def _one(pt):
    grp, cls = _G["grp"], _G["cls"]; fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm"); os.close(fd)
    X = np.zeros((len(GROUPS), NB), np.int16); Rg = np.zeros(NB, np.int16); Ot = np.zeros(NB, np.int16); tog = {}
    try:
        subprocess.run([_G["sim"], "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd], cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code_of, last, cur, defs = {}, {}, 0, True
        with open(vcd) as fh:
            for line in fh:
                if defs:
                    ls = line.lstrip()
                    if ls.startswith("$var"):
                        p = ls.split()
                        if len(p) >= 6 and p[4] in cls: code_of[p[3]] = p[4]
                    elif ls.startswith("$enddefinitions"): defs = False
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
                if last.get(n) is not None and last[n] != v:
                    rel = cur - T0
                    if 0 <= rel < CYCLE:
                        b = rel // BIN; g = grp.get(n)
                        if cls[n][0] == "reg": Rg[b] += 1
                        elif g is not None: X[g, b] += 1; tog[n] = tog.get(n, 0) + 1
                        else: Ot[b] += 1
                last[n] = v
    finally:
        if os.path.exists(vcd): os.unlink(vcd)
    F = np.zeros(len(GROUPS), np.int16)
    T = np.zeros(len(grp), np.int8)
    for n, t in tog.items(): F[grp[n]] += t % 2; T[_G["ix"][n]] = min(t, 127)
    return X, F, Rg, Ot, T
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True, choices=["l2", "l3"]); ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=20260731); ap.add_argument("-j", type=int, default=12); ap.add_argument("--out", default=None); a = ap.parse_args()
    pts = np.random.default_rng(a.seed).integers(0, 1 << 64, size=a.n, dtype=np.uint64)       # same plaintexts as campaign_n1000.py
    g = group_map(); print("nets mapped to groups: %d" % len(g), flush=True)
    with Pool(a.j, initializer=_init, initargs=(os.path.join(BUILD, "cvcsim_" + a.run),)) as pool:
        res = []
        for k, r in enumerate(pool.imap(_one, [int(x) for x in pts], chunksize=4)):
            res.append(r)
            if (k + 1) % 100 == 0: print("  %d/%d" % (k + 1, a.n), flush=True)
    out = a.out or os.path.join(RES, "prince_ops_%s_n%d.npz" % (a.run, a.n))
    np.savez_compressed(out, X=np.array([r[0] for r in res]), F=np.array([r[1] for r in res]), REG=np.array([r[2] for r in res]), OTHER=np.array([r[3] for r in res]), pts=pts, groups=np.array(GROUPS), bin_ps=BIN,
                        T=np.array([r[4] for r in res]), nets=np.array(sorted(g)), logical=np.array([LOGICAL[n] for n in sorted(g)]))
    print("wrote", out)
