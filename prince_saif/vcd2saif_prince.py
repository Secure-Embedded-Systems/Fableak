#!/usr/bin/env python3
# Description: Per-layer SAIF files from PRINCE VCDs
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os, sys, subprocess, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE); BUILD = os.path.join(BASE, "build")
sys.path.insert(0, HERE); from tvla_campaign import net_classes, KEY  # noqa
T0, CYCLE, BIN = 3066000, 84000, 100; OUT = os.path.join(BASE, "saif_2026-09-23")
cls = net_classes(); pts = np.load(os.path.join(BUILD, "n1000_l3.npz"), allow_pickle=True)["pts"]; pt = int(pts[0])
def simulate(exe, vcd):
    if os.path.exists(vcd): return
    subprocess.run([os.path.join(BUILD, exe), "+pt=%016x" % pt, "+key=%s" % KEY, "+vcd=%s" % vcd], cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def parse(path):
    code_of, ch = {}, {}; in_defs = True; t = 0
    with open(path) as fh:
        for line in fh:
            if in_defs:
                ls = line.lstrip()
                if ls.startswith("$var"):
                    p = ls.split()
                    if len(p) >= 6 and p[4] in cls: code_of[p[3]] = p[4]
                elif ls.startswith("$enddefinitions"): in_defs = False
                continue
            c = line[0]
            if c == "#": t = int(line[1:]); continue
            if c in "bB":
                parts = line.split()
                if len(parts) < 2: continue
                val, code = parts[0][1:], parts[1]
            elif c in "01xzXZ": val, code = c, line[1:].strip()
            else: continue
            n = code_of.get(code)
            if n is not None: ch.setdefault(n, []).append((t, val))
    return ch
def stats(ch, kind):
    W0, W1 = T0, T0 + CYCLE; hist = np.zeros(CYCLE // BIN, int); tc = {}; t1 = {}
    for n, ev in ch.items():
        if cls[n][0] != kind: continue
        v = None; tprev = W0; cnt = 0; hi = 0
        for (t, c) in ev:
            if t < W0: v = c; continue
            if t >= W1: break
            if v is not None and c in "01" and v in "01" and c != v: cnt += 1; hist[(t - W0) // BIN] += 1
            if v == "1": hi += t - tprev
            tprev = t; v = c
        if v == "1": hi += W1 - tprev
        tc[n] = cnt; t1[n] = hi
    return tc, t1, hist
def write_saif(path, tc, t1):
    with open(path, "w") as f:
        f.write('(SAIFILE\n(SAIFVERSION "2.0")\n(DIRECTION "backward")\n(DESIGN prince_cw305)\n(DATE "%s")\n(VENDOR "FabLeak")\n(PROGRAM_NAME "vcd2saif_prince.py")\n(VERSION "1.0")\n(DIVIDER / )\n(TIMESCALE 1 ps)\n(DURATION %d)\n(INSTANCE prince_cw305\n  (NET\n' % (time.strftime("%Y-%m-%d %H:%M"), CYCLE))
        for n in tc: f.write('    (%s\n      (T0 %d) (T1 %d) (TX 0) (TC %d) (IG 0)\n    )\n' % (n.replace("\\", "").replace(" ", ""), CYCLE - t1[n], t1[n], tc[n]))
        f.write('  )\n)\n)\n')
v2, v3 = os.path.join(OUT, "trace0_celldelay.vcd"), os.path.join(OUT, "trace0_routedelay.vcd"); simulate("cvcsim_l2", v2); simulate("cvcsim_l3", v3)
c2, c3 = parse(v2), parse(v3)
tcL1, t1L1, hL1 = stats(c2, "reg"); tcL2, t1L2, hL2 = stats(c2, "comb"); tcL3, t1L3, hL3 = stats(c3, "comb")
for nm, tc, t1 in (("L1_registers", tcL1, t1L1), ("L2_cells", tcL2, t1L2), ("L3_routes", tcL3, t1L3)): write_saif(os.path.join(OUT, "%s_%d_%d.saif" % (nm, T0, T0 + CYCLE)), tc, t1)
S = np.load(os.path.join(BUILD, "n1000_l2.npz"), allow_pickle=True)["S"][0]; S3 = np.load(os.path.join(BUILD, "n1000_l3.npz"), allow_pickle=True)["S"][0]
def span(h): nz = np.where(h > 0)[0]; return "%.1f to %.1f ns" % (nz[0] * BIN / 1000, (nz[-1] + 1) * BIN / 1000) if len(nz) else "none"
print("plaintext %016x | L1 toggles %d (%d nets) span %s | L2 %d (%d nets, >1 edge %d) span %s | L3 %d (%d nets, >1 edge %d) span %s" % (pt, sum(tcL1.values()), sum(1 for v in tcL1.values() if v), span(hL1), sum(tcL2.values()), sum(1 for v in tcL2.values() if v), sum(1 for v in tcL2.values() if v > 1), span(hL2), sum(tcL3.values()), sum(1 for v in tcL3.values() if v), sum(1 for v in tcL3.values() if v > 1), span(hL3)))
print("archive scalars for this trace: L1 (HD x C_REG) %.2f -> %d register bit changes; L2 load-weighted %.1f; L3 load-weighted %.4g" % (S[0], round(S[0] / 2.7419), S[1], S3[2]))
json.dump({"pt": "%016x" % pt, "window_ps": [T0, T0 + CYCLE], "bin_ps": BIN, "hist100ps": {"L1": hL1.tolist(), "L2": hL2.tolist(), "L3": hL3.tolist()}}, open(os.path.join(OUT, "hist_%d_%d.json" % (T0, T0 + CYCLE)), "w"))
print("SAIF files in", OUT)
