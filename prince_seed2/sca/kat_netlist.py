#!/usr/bin/env python3
# Description: Evaluate the generated LUT netlist directly and check it against the published PRINCE test vectors
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import re
import sys

from ref_prince import RC, KATS, prince

PATH = sys.argv[1] if len(sys.argv) > 1 else "../rtl/PLcore.v"

GATE = re.compile(
    r"LUT(\d)\s*#\(\s*\.INIT\(\s*\d+'h([0-9A-Fa-f]+)\s*\)\s*\)\s*(\S+)\s*\((.*?)\);")
PORT = re.compile(r"\.(O|I\d)\(\s*([A-Za-z_][A-Za-z0-9_]*(?:\[\d+\])*)\s*\)")

gates = []
with open(PATH) as fh:
    for line in fh:
        m = GATE.search(line)
        if not m:
            continue
        width, init, name = int(m.group(1)), int(m.group(2), 16), m.group(3)
        ports = dict(PORT.findall(m.group(4)))
        ins = [ports["I%d" % k] for k in range(width)]
        gates.append((ports["O"], init, ins, name))

print("parsed %d LUT primitives from %s" % (len(gates), PATH))


def evaluate(pt, k0, k1):
    net = {}
    k0p = ((k0 >> 1) | ((k0 & 1) << 63)) ^ (k0 >> 63)
    for i in range(64):
        net["Msg[%d]" % i] = (pt >> i) & 1
        net["k0[%d]" % i] = (k0 >> i) & 1
        net["k1[%d]" % i] = (k1 >> i) & 1
        net["k0p[%d]" % i] = (k0p >> i) & 1
        for r, v in enumerate(RC):
            net["rc%d[%d]" % (r, i)] = (v >> i) & 1

    pending = list(gates)
    guard = 0
    while pending:
        guard += 1
        if guard > len(gates) + 5:
            raise RuntimeError("netlist did not converge: %d gates unresolved, "
                               "e.g. %s" % (len(pending), pending[0][3]))
        again = []
        for o, init, ins, name in pending:
            if all(i in net for i in ins):
                idx = 0
                for k, i in enumerate(ins):
                    idx |= net[i] << k
                net[o] = (init >> idx) & 1
            else:
                again.append((o, init, ins, name))
        if len(again) == len(pending):
            raise RuntimeError("netlist stuck: %s missing %s"
                               % (again[0][3],
                                  [i for i in again[0][2] if i not in net]))
        pending = again

    ct = 0
    for i in range(64):
        ct |= net["Cipher[%d]" % i] << i
    return ct


ok = True
for pt, k0, k1, want in KATS:
    got = evaluate(pt, k0, k1)
    good = got == want
    ok &= good
    print("%s pt=%016x k0=%016x k1=%016x -> %016x (want %016x)"
          % ("PASS" if good else "FAIL", pt, k0, k1, got, want))

import random
random.seed(20260730)
rand_ok = True
for _ in range(24):
    pt = random.getrandbits(64)
    k0 = random.getrandbits(64)
    k1 = random.getrandbits(64)
    if evaluate(pt, k0, k1) != prince(pt, k0, k1):
        rand_ok = False
        print("FAIL random pt=%016x k0=%016x k1=%016x" % (pt, k0, k1))
print("24 random vectors vs reference:", "PASS" if rand_ok else "FAIL")

print()
print("NETLIST KAT:", "ALL PASS" if (ok and rand_ok) else "FAILED")
sys.exit(0 if (ok and rand_ok) else 1)
