#!/usr/bin/env python3
# Description: AES-128 constants and the CPA helpers shared by the three attack scripts
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import numpy as np

SBOX = bytes.fromhex(
    "637c777bf26b6fc53001672bfed7ab76ca82c97dfa5947f0add4a2af9ca472c0"
    "b7fd9326363ff7cc34a5e5f171d8311504c723c31896059a071280e2eb27b275"
    "09832c1a1b6e5aa0523bd6b329e32f8453d100ed20fcb15b6acbbe394a4c58cf"
    "d0efaafb434d338545f9027f503c9fa851a3408f929d38f5bcb6da2110fff3d2"
    "cd0c13ec5f974417c4a77e3d645d197360814fdc222a908846eeb814de5e0bdb"
    "e0323a0a4906245cc2d3ac629195e479e7c8376d8dd54ea96c56f4ea657aae08"
    "ba78252e1ca6b4c6e8dd741f4bbd8b8a703eb5664803f60e613557b986c11d9e"
    "e1f8981169d98e949b1e87e9ce5528df8ca1890dbfe6426841992d0fb054bb16")
INV_SBOX = bytes(256)
_t = bytearray(256)
for _i, _v in enumerate(SBOX):
    _t[_v] = _i
INV_SBOX = bytes(_t)
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]

SR_SRC = [(m % 4) + 4 * (((m // 4) + (m % 4)) % 4) for m in range(16)]
INV_SR = SR_SRC

HW = np.array([bin(x).count("1") for x in range(256)], dtype=np.float64)
NP_SBOX = np.frombuffer(SBOX, dtype=np.uint8).astype(np.int64)
NP_INV = np.frombuffer(INV_SBOX, dtype=np.uint8).astype(np.int64)

KEY_CW305 = bytes(range(16))          # tb_cpa_l2.v / tb_cpa_l3.v


def key_expansion(key):
    w = [list(key[4 * i:4 * i + 4]) for i in range(4)]
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [SBOX[b] for b in t]
            t[0] ^= RCON[i // 4 - 1]
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])
    return [bytes(b for word in w[4 * r:4 * r + 4] for b in word) for r in range(11)]


def hyp_lastround(ct, m):
    j = INV_SR[m]
    cm = ct[:, m].astype(np.int64)
    cj = ct[:, j].astype(np.int64)
    g = np.arange(256, dtype=np.int64)[:, None]
    return HW[NP_INV[cm[None, :] ^ g] ^ cj[None, :]]


def hyp_firstround(pt, b):
    pb = pt[:, b].astype(np.int64)
    g = np.arange(256, dtype=np.int64)[:, None]
    return HW[NP_SBOX[pb[None, :] ^ g]]


def corr_rows(H, p):
    Hc = H - H.mean(axis=1, keepdims=True)
    pc = p - p.mean()
    den = np.sqrt((Hc ** 2).sum(axis=1) * (pc ** 2).sum())
    den[den == 0] = np.inf
    return np.abs((Hc @ pc) / den)


def rank_of(rho, true_k):
    return int(np.where(np.argsort(-rho) == true_k)[0][0])


def sweep(H_all, power, true_key, npoints):
    out = []
    for n in npoints:
        ranks = [rank_of(corr_rows(H_all[m][:, :n], power[:n]), true_key[m])
                 for m in range(len(H_all))]
        out.append({"N": int(n),
                    "bytes": int(sum(r == 0 for r in ranks)),
                    "mean_rank": float(np.mean(ranks)),
                    "ranks": ranks})
    return out


def grid(nmax, lo=20):
    g = [20, 30, 50, 75, 100, 150, 200, 250, 300, 400, 500, 600, 700, 800, 900, 1000]
    return [n for n in g if lo <= n <= nmax] or [nmax]
