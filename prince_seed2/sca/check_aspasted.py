#!/usr/bin/env python3
# Description: Characterise exactly what the hand-written (pasted) core computes, versus real PRINCE
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
from ref_prince import (SBOX, SINV, RC, mprime, shiftrows, sub,
                        SR_PERM, SR_INV_PERM, prince, KATS)

def core(x, k0, k1, n_refl, refl_uses_srinv, final_k0p):
    x ^= k0 ^ k1 ^ RC[0]
    for i in range(1, 6):
        x = sub(x, SBOX)
        x = shiftrows(mprime(x), SR_PERM)
        x ^= RC[i] ^ k1
    x = sub(x, SBOX); x = mprime(x); x = sub(x, SINV)
    for i in range(6, 6 + n_refl):
        x ^= RC[i] ^ k1
        x = mprime(shiftrows(x, SR_INV_PERM)) if refl_uses_srinv else mprime(x)
        x = sub(x, SINV)
    if final_k0p:
        x ^= RC[11] ^ k1
        k0p = ((k0 >> 1) | ((k0 & 1) << 63)) ^ (k0 >> 63)
        x ^= k0p
    return x

variants = [
  ("as pasted: 1 reflection round, plain M', Cipher=L8, no k0'", 1, False, False),
  ("commented-out tail enabled: 5 reflection rounds, plain M', ^RC11^k1, no k0'", 5, False, True),
  ("+ inverse ShiftRows restored in reflection rounds", 5, True, True),
]
pt, k0, k1, want = KATS[4]
print("test vector pt=%016x k0=%016x k1=%016x" % (pt, k0, k1))
print("PRINCE expects  %016x\n" % want)
for label, n, srinv, fin in variants:
    got = core(pt, k0, k1, n, srinv, fin)
    hd = bin(got ^ want).count("1")
    print("%-74s %016x  %s (HD=%d)"
          % (label, got, "MATCH" if got == want else "differs", hd))

print()
print("Does the *middle* layer need plain M'?  PRINCE middle = S, M', S^-1 -> yes,")
print("so reusing the plain-M' table there is correct; reusing it in the")
print("reflection rounds drops SR^-1 and is the functional bug.")
