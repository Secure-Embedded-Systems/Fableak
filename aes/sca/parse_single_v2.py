#!/usr/bin/env python3
# Description: Parse one AES VCD into per-net toggle counts
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys, json
VCD, NETMAP, TID, PT, CT = sys.argv[1:6]
nm = json.load(open(NETMAP))
def build(k):
    d = {}
    for n, c in nm[k]:
        for v in {n, n.lstrip("\\"), n.strip(), n.strip().lstrip("\\")}: d[v] = c
    return d
L1n, L2n, L3n = build("L1_FF"), build("L2_Comb"), build("L3_Interconnect")
POP = [bin(x).count("1") for x in range(256)]
def popc(d):
    r = 0
    while d: r += POP[d & 0xff]; d >>= 8
    return r
def key3(base):
    for b in (base, base.lstrip("\\")):
        yield b
vf = open(VCD)
cl1 = {}; cl2 = {}; cl3 = {}; rcode = None
for line in vf:
    s = line.strip()
    if s.startswith("$var"):
        p = s.split(); code = p[3]; base = p[4].split("[")[0]
        for b in key3(base):
            if b in L1n: cl1[code] = L1n[b]
            if b in L2n: cl2[code] = L2n[b]
            if b in L3n: cl3[code] = L3n[b]
        if base.lstrip("\\") == "round_o" and rcode is None: rcode = code
        continue
    if s.startswith("$enddefinitions"): break
def bval(tok):
    v = tok[1:]; return int(v.replace('x','0').replace('z','0'),2) if v else 0
cur = {}; rnd = -1; t = 0
p1 = p2 = p3 = 0.0; times = set()
def hit(c, val, t):
    global p1, p2, p3
    old = cur.get(c, 0)
    if old != val and rnd == 10:
        tg = popc(old ^ val)
        if c in cl1: p1 += cl1[c]*tg
        if c in cl2: p2 += cl2[c]*tg
        if c in cl3: p3 += cl3[c]*tg
        times.add(t)
    cur[c] = val
for line in vf:
    s = line.rstrip("\n")
    if not s: continue
    if s[0] == '#': t = int(s[1:]); continue
    if s[0] in '01xz':
        c = s[1:]
        if c in cl1 or c in cl2 or c in cl3: hit(c, 0 if s[0] in 'xz' else int(s[0]), t)
    elif s[0] in 'bB':
        sp = s.split()
        if len(sp) < 2: continue
        c = sp[1]
        if c == rcode: rnd = bval(sp[0])
        elif c in cl1 or c in cl2 or c in cl3: hit(c, bval(sp[0]), t)
vf.close()
ts = sorted(times); nclust = 0
if ts:
    nclust = 1
    for a, b in zip(ts, ts[1:]):
        if b - a > 500: nclust += 1
sys.stderr.write(f"NCLUST={nclust}{'' if nclust==1 else ' REJECT'}\n")
if nclust == 1:
    print(f"{TID},{PT},{CT},0,0,0,{p1:.1f},{p2:.1f},{p3:.1f}")
