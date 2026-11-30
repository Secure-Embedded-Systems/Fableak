#!/usr/bin/env python3
# Description: Per-net toggle extraction from a CVC VCD, keyed to the netmap
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import json, re
import numpy as np

SITE_RE = re.compile(r'(SLICE_X\d+Y\d+_.+)$')
FF_RE = re.compile(r'_[A-D]5?Q$')
LUT_RE = re.compile(r'_[A-D]O[56]$')
CARRY_RE = re.compile(r'_[A-D]_(XOR|CY)$')

WINDOWS = [("load", 2_350_000, 2_370_000), ("ark", 2_370_000, 2_390_000),
           ("r9", 2_550_000, 2_570_000), ("ct", 2_570_000, 2_590_000)]
FINE_BIN = 100
FINE_W = (2_570_000, 2_590_000)
NFINE = (FINE_W[1] - FINE_W[0]) // FINE_BIN


def build_index(netmap_path):
    nm = json.load(open(netmap_path))
    keys = sorted(nm)
    return nm, keys, {k: i for i, k in enumerate(keys)}


def scan_header(f, kidx):
    col, scope = {}, []
    for line in f:
        s = line.strip()
        if s.startswith('$scope'):
            scope.append(s.split()[2])
        elif s.startswith('$upscope'):
            if scope:
                scope.pop()
        elif s.startswith('$var'):
            p = s.split()
            if int(p[2]) != 1 or len(scope) != 3:
                continue
            name = p[4]
            if not (FF_RE.search(name) or LUT_RE.search(name) or CARRY_RE.search(name)):
                continue
            m = SITE_RE.search(name)
            if m and m.group(1) in kidx:
                col[p[3]] = kidx[m.group(1)]
        elif s.startswith('$enddefinitions'):
            break
    return col


def extract(vcd, kidx, nkeys, want_fine=True):
    T = np.zeros((len(WINDOWS), nkeys), dtype=np.int32)
    fine = np.zeros((nkeys, NFINE) if want_fine else (0, 0), dtype=np.int16)
    with open(vcd, 'r', errors='replace') as f:
        col = scan_header(f, kidx)
        if not col:
            raise SystemExit(f"{vcd}: no netmap nets matched")
        cur = dict.fromkeys(col, 'x')
        t, wi, fb = 0, -1, -1

        def change(code, nv):
            nonlocal cur
            v = cur.get(code)
            if v is None:
                return
            if (v == '0' and nv == '1') or (v == '1' and nv == '0'):
                c = col[code]
                if wi >= 0:
                    T[wi, c] += 1
                    if fb >= 0:
                        fine[c, fb] += 1
            cur[code] = nv

        for line in f:
            c0 = line[0]
            if c0 == '#':
                t = int(line[1:])
                if t >= WINDOWS[-1][2]:
                    break
                wi = -1
                for i, (_, lo, hi) in enumerate(WINDOWS):
                    if lo <= t < hi:
                        wi = i
                        break
                fb = ((t - FINE_W[0]) // FINE_BIN
                      if want_fine and FINE_W[0] <= t < FINE_W[1] else -1)
            elif c0 in '01xzXZ':
                change(line[1:].rstrip('\n'), 'x' if c0 in 'xzXZ' else c0)
            elif c0 in 'bB':
                p = line.split()
                if len(p) == 2:
                    b = p[0][-1].lower()
                    change(p[1], 'x' if b in 'xz' else b)
    return T, fine
