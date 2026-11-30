#!/usr/bin/env python3
# Description: Reference PRINCE, validated against the published test vectors, plus checks that the LUT INIT values and
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI

SBOX = [0xB,0xF,0x3,0x2,0xA,0xC,0x9,0x1,0x6,0x7,0x8,0x0,0xE,0x5,0xD,0x4]
SINV = [0]*16
for i, v in enumerate(SBOX):
    SINV[v] = i

RC = [
    0x0000000000000000, 0x13198a2e03707344, 0xa4093822299f31d0,
    0x082efa98ec4e6c89, 0x452821e638d01377, 0xbe5466cf34e90c6c,
    0x7ef84f78fd955cb1, 0x85840851f1ac43aa, 0xc882d32f25323c54,
    0x64a51195e0e3610d, 0xd3b5a399ca0c2399, 0xc0ac29b7c97c50dd,
]

# ---------------------------------------------------------------- M' matrix --
m0 = [[0,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]]
m1 = [[1,0,0,0],[0,0,0,0],[0,0,1,0],[0,0,0,1]]
m2 = [[1,0,0,0],[0,1,0,0],[0,0,0,0],[0,0,0,1]]
m3 = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,0]]


def block(rows):
    out = [[0]*16 for _ in range(16)]
    for br in range(4):
        for bc in range(4):
            sub = rows[br][bc]
            for r in range(4):
                for c in range(4):
                    out[br*4+r][bc*4+c] = sub[r][c]
    return out


M0h = block([[m0,m1,m2,m3],[m1,m2,m3,m0],[m2,m3,m0,m1],[m3,m0,m1,m2]])
M1h = block([[m1,m2,m3,m0],[m2,m3,m0,m1],[m3,m0,m1,m2],[m0,m1,m2,m3]])

MPRIME = [[0]*64 for _ in range(64)]
for bi, mat in enumerate([M0h, M1h, M1h, M0h]):
    for r in range(16):
        for c in range(16):
            MPRIME[bi*16+r][bi*16+c] = mat[r][c]


def bit_of(state, pos):
    return (state >> (63 - pos)) & 1


def mprime(state):
    out = 0
    for r in range(64):
        acc = 0
        for c in range(64):
            if MPRIME[r][c]:
                acc ^= bit_of(state, c)
        out |= acc << (63 - r)
    return out


SR_PERM = [0]*16      # SR_PERM[dst_nibble] = src_nibble
for i in range(16):
    row, col = i % 4, i // 4
    src_col = (col + row) % 4
    SR_PERM[i] = src_col * 4 + row
SR_INV_PERM = [0]*16
for d, s in enumerate(SR_PERM):
    SR_INV_PERM[s] = d


def nib(state, i):
    return (state >> (60 - 4*i)) & 0xF


def from_nibs(ns):
    out = 0
    for i, v in enumerate(ns):
        out |= (v & 0xF) << (60 - 4*i)
    return out


def shiftrows(state, perm):
    return from_nibs([nib(state, perm[i]) for i in range(16)])


def sub(state, table):
    return from_nibs([table[nib(state, i)] for i in range(16)])


# ------------------------------------------------------------------ PRINCE ---
def prince_core(x, k1):
    x ^= k1 ^ RC[0]
    for i in range(1, 6):                      # 5 forward rounds
        x = sub(x, SBOX)
        x = shiftrows(mprime(x), SR_PERM)
        x ^= RC[i] ^ k1
    x = sub(x, SBOX)                           # middle
    x = mprime(x)
    x = sub(x, SINV)
    for i in range(6, 11):                     # 5 reflection rounds
        x ^= RC[i] ^ k1
        x = mprime(shiftrows(x, SR_INV_PERM))
        x = sub(x, SINV)
    x ^= RC[11] ^ k1
    return x


def prince(pt, k0, k1):
    k0p = ((k0 >> 1) | ((k0 & 1) << 63)) ^ (k0 >> 63)
    return prince_core(pt ^ k0, k1) ^ k0p


KATS = [
    (0x0000000000000000, 0x0000000000000000, 0x0000000000000000, 0x818665aa0d02dfda),
    (0xffffffffffffffff, 0x0000000000000000, 0x0000000000000000, 0x604ae6ca03c20ada),
    (0x0000000000000000, 0xffffffffffffffff, 0x0000000000000000, 0x9fb51935fc3df524),
    (0x0000000000000000, 0x0000000000000000, 0xffffffffffffffff, 0x78a54cbe737bb7ef),
    (0x0123456789abcdef, 0x0000000000000000, 0xfedcba9876543210, 0xae25ad3ca8fa9ccf),
]

if __name__ == "__main__":
    print("PRINCE S-box  :", " ".join("%X" % v for v in SBOX))
    print("PRINCE S-inv  :", " ".join("%X" % v for v in SINV))
    print("SR_PERM       :", SR_PERM)
    print()
    ok = True
    for pt, k0, k1, want in KATS:
        got = prince(pt, k0, k1)
        good = got == want
        ok &= good
        print("%s pt=%016x k0=%016x k1=%016x -> %016x (want %016x)"
              % ("PASS" if good else "FAIL", pt, k0, k1, got, want))
    print()
    print("reference PRINCE KAT:", "ALL PASS" if ok else "FAILED")
