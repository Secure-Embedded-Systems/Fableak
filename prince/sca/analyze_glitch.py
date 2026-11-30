#!/usr/bin/env python3
# Description: Glitch-energy analysis and alpha sweep on the PRINCE vehicle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys

import numpy as np

SBOX = [0xB, 0xF, 0x3, 0x2, 0xA, 0xC, 0x9, 0x1,
        0x6, 0x7, 0x8, 0x0, 0xE, 0x5, 0xD, 0x4]
KK = 0xfedcba9876543210          # k0 ^ k1, the quantity a round-1 attack recovers
ALPHAS = [0.0, 0.25, 0.5, 0.637, 0.7, 0.85, 1.0]


def hyp_bits(pts, nib, kguess):
    v = ((pts >> np.uint64(4 * nib)) & np.uint64(0xF)).astype(np.int64)
    s = np.array(SBOX, dtype=np.int64)[v ^ kguess]
    s0 = SBOX[0]
    return np.stack([((s >> j) & 1) ^ ((s0 >> j) & 1) for j in range(4)], axis=1)


def corr(a, b):
    a = a - a.mean()
    b = b - b.mean()
    d = np.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d else 0.0


def load(path):
    d = np.load(path, allow_pickle=True)
    T = d["T"].astype(np.int64)
    pts = d["pts"].astype(np.uint64)
    F = T % 2
    G = T - F
    return T, F, G, pts, d["widths"]


def report(tag, path):
    T, F, G, pts, W = load(path)
    n, nets = T.shape
    print("=" * 72)
    print("%s   (%s)   traces=%d nets=%d" % (tag, path, n, nets))
    print("=" * 72)

    tot_T, tot_F, tot_G = T.sum(), F.sum(), G.sum()
    print("  total transitions T = %d   functional F = %d   glitch G = %d"
          % (tot_T, tot_F, tot_G))
    print("  toggles per value change  T/F = %.3f" % (tot_T / max(tot_F, 1)))
    print("  glitch share of activity  G/T = %.3f" % (tot_G / max(tot_T, 1)))

    pred = np.zeros_like(F)
    for nib in range(16):
        h = hyp_bits(pts, nib, (KK >> (4 * nib)) & 0xF)
        for j in range(4):
            pred[:, 4 * nib + j] = h[:, j]
    agree = (pred == F).mean()
    print("  measured F matches the correct-key prediction on %.4f of net-traces"
          % agree)

    # --- where do glitches sit? ---------------------------------------------
    chg = pred == 1
    gc = G[chg].mean() if chg.any() else 0.0
    gn = G[~chg].mean() if (~chg).any() else 0.0
    print("  mean G on nets that DO change value     : %.4f" % gc)
    print("  mean G on nets that do NOT change value : %.4f" % gn)
    if gc > 0:
        print("  concentration ratio (non-changing / changing) : %.2fx" % (gn / gc))

    hw = pred.reshape(n, 16, 4).sum(axis=2)          # per-nibble Hamming weight
    Fn = F.reshape(n, 16, 4).sum(axis=2)
    Gn = G.reshape(n, 16, 4).sum(axis=2)
    Tn = T.reshape(n, 16, 4).sum(axis=2)
    rF = np.mean([corr(Fn[:, i], hw[:, i]) for i in range(16)])
    rG = np.mean([corr(Gn[:, i], hw[:, i]) for i in range(16)])
    rT = np.mean([corr(Tn[:, i], hw[:, i]) for i in range(16)])
    negG = sum(corr(Gn[:, i], hw[:, i]) < 0 for i in range(16))
    print("  r(F,HW) = %+.3f   r(G,HW) = %+.3f   r(T,HW) = %+.3f"
          % (rF, rG, rT))
    print("  r(G,HW) negative on %d of 16 nibbles" % negG)

    # --- alpha sweep: per-nibble CPA ----------------------------------------
    print()
    print("  alpha sweep -- nibbles recovered (of 16), rank of correct key:")
    curve = []
    for a in ALPHAS:
        E = F + a * G
        En = E.reshape(n, 16, 4).sum(axis=2)
        ok = 0
        ranks = []
        for nib in range(16):
            scores = []
            for kg in range(16):
                h = hyp_bits(pts, nib, kg).sum(axis=1)
                scores.append(abs(corr(En[:, nib], h)))
            scores = np.array(scores)
            true_k = (KK >> (4 * nib)) & 0xF
            rank = int((scores > scores[true_k]).sum())
            ranks.append(rank)
            ok += rank == 0
        curve.append((a, ok, float(np.mean(ranks))))
        print("    alpha=%.3f   %2d/16   mean rank %.2f   %s"
              % (a, ok, np.mean(ranks), "#" * ok))
    return curve, W, (tot_T, tot_F, tot_G)


def main():
    paths = sys.argv[1:] or ["camp_l2.npz", "camp_l3.npz", "camp_full.npz"]
    names = {"camp_l2.npz":   "L2   cell timing only (IOPATH)",
             "camp_l3.npz":   "L3   routing timing only (INTERCONNECT)",
             "camp_full.npz": "FULL cells + routing (the physical case)"}
    tags = [names.get(p.split("/")[-1], p) for p in paths]
    out = []
    for tag, p in zip(tags, paths):
        out.append((tag, report(tag, p)))
        print()

    print("=" * 72)
    print("glitch-width distribution (100 ps bins), from the same pass")
    print("=" * 72)
    for tag, (curve, W, _) in out:
        tot = W.sum()
        if not tot:
            continue
        print("  %s   n=%d gaps" % (tag, tot))
        cum = 0
        for b in range(1, 12):
            if W[b]:
                cum += W[b] / tot
                print("     %4d ps  %7d  %5.1f%%  cum %5.1f%%"
                      % (100 * b, W[b], 100 * W[b] / tot, 100 * cum))


if __name__ == "__main__":
    main()
