#!/usr/bin/env python3
# Description: Check the LUT INIT values and M-layer index triples of the hand-written PRINCE core against the KAT-validated
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys
sys.path.insert(0, ".")
from ref_prince import (SBOX, SINV, mprime, shiftrows, SR_PERM, SR_INV_PERM)

sys.path.insert(0, "../rtl")
import importlib.util
spec = importlib.util.spec_from_file_location("gen", "../rtl/gen_princelut.py")

src = open("../rtl/gen_princelut.py").read()
ns = {}
exec(src.split("RC = [")[0].replace('import sys', ''), ns)
M_FWD, M_INV = ns["M_FWD"], ns["M_INV"]
SBOX_INIT, SINV_INIT = ns["SBOX_INIT"], ns["SINV_INIT"]

fails = []


def check(label, cond):
    print("%-58s %s" % (label, "PASS" if cond else "FAIL"))
    if not cond:
        fails.append(label)


# ---------------------------------------------------------------- S-box INIT --
def sbox_from_init(init):
    tbl = []
    for x in range(16):
        v = 0
        for k in (3, 2, 1, 0):
            v |= ((int(init[k], 16) >> x) & 1) << k
        tbl.append(v)
    return tbl


got_s = sbox_from_init(SBOX_INIT)
got_si = sbox_from_init(SINV_INIT)
print("S-box  from INIT 5473/F322/131F/62C7 :", " ".join("%X" % v for v in got_s))
print("PRINCE S-box                         :", " ".join("%X" % v for v in SBOX))
print("S-inv  from INIT 61F1/7632/231F/90B7 :", " ".join("%X" % v for v in got_si))
print("PRINCE S-inv                         :", " ".join("%X" % v for v in SINV))
print()
check("LUT4 S-box INITs equal the PRINCE S-box", got_s == SBOX)
check("LUT4 inverse INITs equal the PRINCE inverse S-box", got_si == SINV)
print()


# -------------------------------------------------------- linear layer deps ---
def deps(fn):
    d = {i: [] for i in range(64)}
    for j in range(64):
        y = fn(1 << j)
        for i in range(64):
            if (y >> i) & 1:
                d[i].append(j)
    return {i: sorted(v) for i, v in d.items()}


fwd_spec = deps(lambda x: shiftrows(mprime(x), SR_PERM))      # S then M' then SR
inv_spec = deps(lambda x: mprime(shiftrows(x, SR_INV_PERM)))  # SR^-1 then M'
mid_spec = deps(mprime)                                        # plain M'

code_fwd = {i: sorted(M_FWD[i]) for i in range(64)}
code_inv = {i: sorted(M_INV[i]) for i in range(64)}

check("forward M-layer triples == SR(M'(x))", code_fwd == fwd_spec)
check("inverse M-layer triples == M'(SR^-1(x))", code_inv == inv_spec)
print()
print("Is the inverse table also a valid plain M' (needed by the middle layer)?")
check("  inverse M-layer triples == M'(x)", code_inv == mid_spec)
check("  forward M-layer triples == M'(x)", code_fwd == mid_spec)

if code_inv != mid_spec:
    diff = [i for i in range(64) if code_inv[i] != mid_spec[i]]
    print("     -> differs on %d of 64 output bits, e.g. bit %d: code %s vs M' %s"
          % (len(diff), diff[0], code_inv[diff[0]], mid_spec[diff[0]]))

print()
print("FAILURES:", fails if fails else "none")
