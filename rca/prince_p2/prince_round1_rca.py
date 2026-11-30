#!/usr/bin/env python3
# Description: PRINCE-P2 per-nibble CPA on the round-1 stages, glitches per nibble, and the most active round-1 nets
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os, re, sys
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PR = os.path.join(M, "prince_seed2"); sys.path.insert(0, os.path.join(PR, "sca"))
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(os.path.dirname(HERE), "results")
from common_n1000 import hyp_hw, true_key_nibbles
Z = {r: np.load(os.path.join(RES, "prince_ops_%s_n1000.npz" % r)) for r in ("l2", "l3")}; pts = Z["l3"]["pts"]; N = len(pts)
log = [str(x) for x in Z["l3"]["logical"]]; nets = [str(x) for x in Z["l3"]["nets"]]; T = {r: Z[r]["T"].astype(float) for r in Z}
H = hyp_hw(pts); kk = true_key_nibbles()                               # H[n, nibble, guess]
def idx(tag, bits=None): return [i for i, l in enumerate(log) if re.match(tag + r"_?\d+$", l) and (bits is None or int(re.search(r"(\d+)$", l).group(1)) in bits)]
def cpa(x, nib):                                                       # rank of the correct guess (ties count as rank 0) and its r
    if x.std() == 0: return 15, 0.0
    r = np.array([np.corrcoef(x, H[:, nib, g])[0, 1] if H[:, nib, g].std() > 0 else 0 for g in range(16)]); a = np.abs(r)
    return int((a > a[kk[nib]] + 1e-12).sum()), r[kk[nib]]
out = open(os.path.join(RES, "prince_round1_rca_2026-11-15.txt"), "w")
def say(s=""):
    print(s); out.write(s + "\n")
say("PRINCE-P2, simulation, N = %d, hypothesis = predicted transitions of the 4 round-1 S-box outputs of a nibble" % N)
SETS = [("S-box round 1, 4 nets of the nibble", lambda n: idx("LS0", range(4 * n, 4 * n + 4))), ("whitening in, 4 nets of the nibble", lambda n: idx("IW", range(4 * n, 4 * n + 4))),
        ("S-box round 1, all 64 nets", lambda n: idx("LS0")), ("M-layer round 1, all 64 nets", lambda n: idx("LM0")), ("key addition round 1, all 64 nets", lambda n: idx("LA0")),
        ("round 1, all 256 nets", lambda n: idx("IW") + idx("LS0") + idx("LM0") + idx("LA0")), ("S-box round 2, all 64 nets", lambda n: idx("LS1")), ("all 2240 core nets", lambda n: list(range(len(log))))]
say("\nRecovered nibbles (rank 0) per set of observed nets")
say("%-40s %-22s %-22s" % ("observed nets", "cell delays", "interconnect delays"))
REC = {}
for name, sel in SETS:
    res = {}
    for r in ("l2", "l3"):
        rk = [cpa(T[r][:, sel(n)].sum(1), n)[0] for n in range(16)]; res[r] = [n for n in range(16) if rk[n] == 0]
    REC[name] = res; say("%-40s %2d  %-18s %2d  %s" % (name, len(res["l2"]), "", len(res["l3"]), res["l3"]))
say("\nPer nibble, S-box round 1 nets, interconnect delays")
say("%6s %5s %8s %6s %8s %9s %9s %10s" % ("nibble", "rank", "r true", "func", "glitches", "r(gl,hyp)", "glitch sd", "recovered"))
rows = []
for n in range(16):
    i = idx("LS0", range(4 * n, 4 * n + 4)); x = T["l3"][:, i]; f = (x % 2).sum(1); g = x.sum(1) - f; h = H[:, n, kk[n]]; rk, rt = cpa(x.sum(1), n)
    rows.append((n, rk, rt, f.mean(), g.mean(), np.corrcoef(g, h)[0, 1] if g.std() > 0 else 0, g.std()))
    say("%6d %5d %+8.3f %6.2f %8.2f %+9.3f %9.2f %10s" % (rows[-1] + ("yes" if rk == 0 else "",)))
a = np.array(rows); rec = a[:, 1] == 0
say("recovered nibbles: mean glitches %.2f, glitch sd %.2f; not recovered: mean glitches %.2f, glitch sd %.2f" % (a[rec, 4].mean(), a[rec, 6].mean(), a[~rec, 4].mean(), a[~rec, 6].mean()))
say("correlation over the 16 nibbles between r of the correct key and mean glitches: %+.2f" % np.corrcoef(a[:, 2], a[:, 4])[0, 1])
m3 = T["l3"].mean(0); m2 = T["l2"].mean(0)
for tag, lab in (("LS0", "S-box round 1"), ("LM0", "M-layer round 1"), ("LA0", "key addition round 1"), ("IW", "whitening in")):
    say("\nMost transitions on average, %s (interconnect delays)" % lab)
    say("%-10s %-34s %7s %7s %9s" % ("signal", "net (site and output pin)", "trans", "cell", "r(hyp)"))
    for i in sorted(idx(tag), key=lambda i: -m3[i])[:6]:
        b = int(re.search(r"(\d+)$", log[i]).group(1)); h = H[:, b // 4, kk[b // 4]]; x = T["l3"][:, i]
        say("%-10s %-34s %7.2f %7.2f %+9.3f" % (log[i], nets[i], m3[i], m2[i], np.corrcoef(x, h)[0, 1] if x.std() > 0 else 0))
say("\nMost transitions on average, whole core (interconnect delays)")
for i in np.argsort(-m3)[:8]: say("%-10s %-34s %7.2f %7.2f" % (log[i], nets[i], m3[i], m2[i]))
out.close()
