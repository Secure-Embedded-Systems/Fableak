#!/usr/bin/env python3
# Description: Experiment D -- do L2 and L3 actually contain glitches? The eta parameter only has a lever to pull where G > 0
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
RES = os.path.abspath(os.path.join(HERE, "..", "results_n1000_2026-07-31"))
sys.path.insert(0, HERE)
from tvla_campaign import net_classes                    # noqa: E402
from campaign_n1000 import T0, CYCLE, KEY                # noqa: E402

_G = {}


def _init(sim):
    cls = net_classes()
    comb = sorted(n for n, (k, _) in cls.items() if k == "comb")
    cone = set(l.strip() for l in open(os.path.join(BUILD, "netmap_sbox1_keys.txt"))
               if l.strip())
    _G.update(sim=sim, cls=cls, comb=comb,
              ix={n: i for i, n in enumerate(comb)},
              iscone=np.array([n in cone for n in comb]))


def _one(pt):
    cls, ix = _G["cls"], _G["ix"]
    T = np.zeros(len(ix), dtype=np.int32)
    Wh = np.zeros(128, dtype=np.int64)
    fd, vcd = tempfile.mkstemp(suffix=".vcd", dir="/dev/shm")
    os.close(fd)
    try:
        subprocess.run([_G["sim"], "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd],
                       cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code_of, last, prev = {}, {}, {}
        cur, in_defs = 0, True
        with open(vcd) as fh:
            for line in fh:
                if in_defs:
                    ls = line.lstrip()
                    if ls.startswith("$var"):
                        p = ls.split()
                        if len(p) >= 6 and p[4] in ix:
                            code_of[p[3]] = p[4]
                    elif ls.startswith("$enddefinitions"):
                        in_defs = False
                    continue
                c = line[0]
                if c == "#":
                    cur = int(line[1:]); continue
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
                    last[n] = None; continue
                if last.get(n) is not None and last[n] != v:
                    rel = cur - T0
                    if 0 <= rel < CYCLE:
                        T[ix[n]] += 1
                        p_ = prev.get(n)
                        if p_ is not None:
                            g = (cur - p_) // 10          # 10 ps resolution
                            if 0 <= g < 128:
                                Wh[g] += 1
                        prev[n] = cur
                last[n] = v
    finally:
        if os.path.exists(vcd):
            os.unlink(vcd)
    return T, Wh


def stats(T, mask, tag):
    t = T[:, mask].astype(np.int64)
    F = t % 2
    G = t - F
    sw = t > 0                          # nets that switched at all
    gl = t > 1                          # nets that switched more than once
    n_sw = sw.sum()
    return dict(scope=tag, nets=int(mask.sum()),
                sw_per_trace=n_sw / t.shape[0],
                pct_gt1=100.0 * gl.sum() / max(n_sw, 1),
                TF=t.sum() / max(F.sum(), 1),
                GT=G.sum() / max(t.sum(), 1),
                Gtot=int(G.sum()), Ttot=int(t.sum()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("-j", "--jobs", type=int, default=12)
    ap.add_argument("--seed", type=int, default=20260731)
    a = ap.parse_args()

    rng = np.random.default_rng(a.seed)
    pts = rng.integers(0, 1 << 64, size=a.n, dtype=np.uint64)

    cls = net_classes()
    comb = sorted(n for n, (k, _) in cls.items() if k == "comb")
    cone = set(l.strip() for l in open(os.path.join(BUILD, "netmap_sbox1_keys.txt"))
               if l.strip())
    iscone = np.array([n in cone for n in comb])

    print("=" * 78)
    print("D. GLITCH CONTENT OF EACH ANNOTATION -- PRINCE, N=%d traces" % a.n)
    print("   evaluation cycle only; T = F + G exactly, by parity")
    print("=" * 78)
    print("   %-8s %-8s %8s %9s %9s %8s %8s"
          % ("annot.", "scope", "nets", "sw/trace", "%T>1", "T/F", "G/T"))

    allout = {}
    for ann in ("l2", "l3", "full"):
        with Pool(a.jobs, initializer=_init, initargs=("./cvcsim_" + ann,)) as pool:
            res = pool.map(_one, [int(x) for x in pts], chunksize=4)
        T = np.stack([r[0] for r in res])
        Wh = np.sum([r[1] for r in res], axis=0)
        for tag, mask in (("cone", iscone), ("deep", ~iscone),
                          ("design", np.ones_like(iscone))):
            s = stats(T, mask, tag)
            print("   %-8s %-8s %8d %9.1f %8.1f%% %8.3f %8.3f"
                  % (ann, tag, s["nets"], s["sw_per_trace"], s["pct_gt1"],
                     s["TF"], s["GT"]))
            allout["%s_%s" % (ann, tag)] = np.array(
                [s["nets"], s["sw_per_trace"], s["pct_gt1"], s["TF"], s["GT"]])
        allout["widths_" + ann] = Wh
        # glitch width distribution, 10 ps resolution
        tot = Wh.sum()
        if tot:
            cum = np.cumsum(Wh) / tot
            q = [int(np.searchsorted(cum, p) * 10) for p in (0.25, 0.5, 0.75, 0.9)]
            print("   %-8s %-8s gap widths: median %d ps, quartiles %d/%d ps, p90 %d ps"
                  % (ann, "", q[1], q[0], q[2], q[3]))
        print()

    np.savez_compressed(os.path.join(RES, "an_glitch_audit.npz"), **allout)
    print("   wrote an_glitch_audit.npz")




if __name__ == "__main__":
    main()
