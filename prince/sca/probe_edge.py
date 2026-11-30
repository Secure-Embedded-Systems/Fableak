#!/usr/bin/env python3
# Description: Locate the operand-load clock edge, to anchor a time axis common to all three delay annotations. The cone's
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import subprocess
import sys
import tempfile

BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tvla_campaign import net_classes

KEY = "0000000000000000fedcba9876543210"
cls = net_classes()
regs = {n for n, (k, _) in cls.items() if k == 'reg'}


def reg_events(sim, pt, lo, hi):
    fd, v = tempfile.mkstemp(suffix='.vcd', dir='/dev/shm')
    os.close(fd)
    try:
        subprocess.run([sim, '+pt=%016x' % pt, '+key=' + KEY, '+vcd=' + v],
                       cwd=BUILD, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        code_of, last, out = {}, {}, []
        cur, in_defs = 0, True
        for line in open(v):
            if in_defs:
                ls = line.lstrip()
                if ls.startswith('$var'):
                    p = ls.split()
                    if len(p) >= 6 and p[4] in regs:
                        code_of[p[3]] = p[4]
                elif ls.startswith('$enddefinitions'):
                    in_defs = False
                continue
            c = line[0]
            if c == '#':
                cur = int(line[1:]); continue
            if c in 'bB':
                parts = line.split()
                if len(parts) < 2:
                    continue
                val, code = parts[0][1:], parts[1]
            elif c in '01xzXZ':
                val, code = c, line[1:].strip()
            else:
                continue
            n = code_of.get(code)
            if n is None:
                continue
            vv = val[-1] if val else 'x'
            if vv not in '01':
                last[n] = None; continue
            if last.get(n) is not None and last[n] != vv and lo <= cur <= hi:
                out.append((cur, n))
            last[n] = vv
        return out
    finally:
        os.unlink(v)


for ann in ('l2', 'l3', 'full'):
    ev = reg_events('./cvcsim_' + ann, 0x0123456789abcdef, 3000000, 3200000)
    ts = sorted({t for t, _ in ev})
    print('%-5s register transitions in [3.00,3.20] us: %d distinct times %s'
          % (ann, len(ts), ts[:6]))
    if ts:
        n0 = [n for t, n in ev if t == ts[0]][:3]
        print('        earliest at %d ps, e.g. %s' % (ts[0], n0))
