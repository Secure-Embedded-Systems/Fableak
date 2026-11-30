#!/usr/bin/env python3
# Description: Shared, vectorised statistics for the N=1000 PRINCE analyses
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import numpy as np

SBOX = [0xB, 0xF, 0x3, 0x2, 0xA, 0xC, 0x9, 0x1,
        0x6, 0x7, 0x8, 0x0, 0xE, 0x5, 0xD, 0x4]
KK = 0xfedcba9876543210          # k0 ^ k1, what a round-1 attack recovers
S0 = SBOX[0]                     # every net starts from S(0) after reset


def hyp_bits(pts, nib, kguess):
    v = ((pts >> np.uint64(4 * nib)) & np.uint64(0xF)).astype(np.int64)
    s = np.array(SBOX, dtype=np.int64)[v ^ kguess]
    return np.stack([((s >> j) & 1) ^ ((S0 >> j) & 1) for j in range(4)], axis=1)


def hyp_hw(pts):
    N = len(pts)
    H = np.zeros((N, 16, 16), dtype=np.float64)
    for nib in range(16):
        for kg in range(16):
            H[:, nib, kg] = hyp_bits(pts, nib, kg).sum(axis=1)
    return H


def true_key_nibbles():
    return np.array([(KK >> (4 * i)) & 0xF for i in range(16)], dtype=int)


def _std_cols(A):
    A = A - A.mean(axis=0, keepdims=True)
    nrm = np.sqrt((A * A).sum(axis=0, keepdims=True))
    nrm[nrm == 0] = np.inf
    return A / nrm


def corr_matrix(A, B):
    return _std_cols(np.asarray(A, float)).T @ _std_cols(np.asarray(B, float))


def corr(a, b):
    a = np.asarray(a, float) - np.mean(a)
    b = np.asarray(b, float) - np.mean(b)
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d else 0.0


def welch_all(x, B):
    x = np.asarray(x, float)
    B = np.asarray(B, float)
    N = len(x)
    n1 = B.sum(axis=0)
    n0 = N - n1
    s1 = x @ B
    s0 = x.sum() - s1
    q1 = (x * x) @ B
    q0 = (x * x).sum() - q1
    with np.errstate(invalid="ignore", divide="ignore"):
        m1, m0 = s1 / n1, s0 / n0
        v1 = (q1 - n1 * m1 * m1) / (n1 - 1)
        v0 = (q0 - n0 * m0 * m0) / (n0 - 1)
        den = np.sqrt(v1 / n1 + v0 / n0)
        t = (m1 - m0) / den
    return np.abs(np.nan_to_num(t, nan=0.0, posinf=0.0, neginf=0.0))


def max_t(x, B):
    return float(welch_all(x, B).max())


def perm_null(x, B, nperm, rng):
    x = np.asarray(x, float)
    out = np.empty(nperm)
    for k in range(nperm):
        out[k] = max_t(x[rng.permutation(len(x))], B)
    return out


def transition_bits(pts):
    n = len(pts)
    B = np.zeros((n, 64), dtype=np.int8)
    for nb in range(16):
        v = ((pts >> np.uint64(4 * nb)) & np.uint64(0xF)).astype(np.int64)
        s = np.array(SBOX, dtype=np.int64)[v ^ ((KK >> (4 * nb)) & 0xF)]
        for j in range(4):
            B[:, 4 * nb + j] = ((s >> j) & 1) ^ ((S0 >> j) & 1)
    return B


def cpa_nibbles(traces, H, tk):
    A = np.asarray(traces, float)
    if A.ndim == 1:
        A = A[:, None]
    m = A.shape[1]
    N = A.shape[0]
    C = np.abs(corr_matrix(A, H.reshape(N, 256)))       # (m, 256)
    C = C.reshape(m, 16, 16)
    nrec = np.zeros(m, dtype=int)
    rcor = np.zeros(m)
    for nib in range(16):
        c = C[:, nib, :]                                 # (m, 16)
        rt = c[:, tk[nib]]
        other = np.delete(c, tk[nib], axis=1).max(axis=1)
        nrec += (rt > other).astype(int)
        rcor += rt
    return nrec, rcor / 16.0
