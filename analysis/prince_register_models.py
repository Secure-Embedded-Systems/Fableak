#!/usr/bin/env python3
# Description: PRINCE round-1 cone residual control under per-nibble register and cell models, cross-fitted, N=1000
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import json, os, sys, numpy as np
M = os.environ.get("FABLEAK_ROOT", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRI = os.path.join(M, sys.argv[1] if len(sys.argv) > 1 else "prince"); sys.path.insert(0, os.path.join(M, "prince", "sca"))
from common_n1000 import hyp_hw, true_key_nibbles, corr  # noqa
from tvla_campaign import C_ROUTE, C_LUT  # noqa
OUT = os.path.dirname(os.path.abspath(__file__)); K = 5

def design(X): return np.column_stack([np.ones(len(X)), np.asarray(X, float).reshape(len(X), -1)])
def resid_in(y, X):
    D = design(X); return y - D @ np.linalg.lstsq(D, y, rcond=None)[0]
def resid_cross(y, X, k=K, seed=1):
    N = len(y); f = np.random.default_rng(seed).permutation(N) % k; D = design(X); e = np.empty(N)
    for j in range(k):
        tr, te = f != j, f == j; b = np.linalg.lstsq(D[tr], y[tr], rcond=None)[0]; e[te] = y[te] - D[te] @ b
    return e
def cpa_pernib(P, H, tk):
    ranks = []
    for nib in range(16):
        if P[:, nib].std() < 1e-9: ranks.append(15); continue
        c = np.abs(np.array([corr(P[:, nib], H[:, nib, kg]) for kg in range(16)])); ranks.append(int((c > c[tk[nib]]).sum()))
    ranks = np.array(ranks); return int((ranks == 0).sum()), float(ranks.mean()), ranks.tolist()
def main():
    d = {k: np.load(os.path.join(PRI, "build", "n1000_%s.npz" % k), allow_pickle=True) for k in ("l2", "l3")}
    pts = d["l3"]["pts"].astype(np.uint64); N = len(pts); H = hyp_hw(pts); tk = true_key_nibbles()
    L1 = d["l2"]["S"][:, 0].astype(float)
    T2 = d["l2"]["Tcone"].astype(np.int64); T3 = d["l3"]["Tcone"].astype(np.int64)
    F2, G2 = T2 % 2, T2 - T2 % 2; F3, G3 = T3 % 2, T3 - T3 % 2
    nibs = np.array([((pts >> np.uint64(4 * i)) & np.uint64(0xF)).astype(np.int64) for i in range(16)]).T   # (N,16)
    hw_in = np.vectorize(lambda v: bin(v).count("1"))(nibs).astype(float)                                   # input register HD from reset zero
    bits_in = np.stack([(nibs[:, i] >> j) & 1 for i in range(16) for j in range(4)], 1).astype(float)          # 64 plaintext bits
    hb = np.array([H[:, nib, tk[nib]] for nib in range(16)]).T
    print("PRINCE cone N=%d; per-nibble CPA on the nibble's own four nets; models: whole-design L1 scalar, input-register nibble HD, four input bits, cell activity" % N)
    print("  r(input nibble HD, hypothesis) mean %.3f; r(L1, input nibble HD) mean %.3f" % (
        np.mean([corr(hw_in[:, i], hb[:, i]) for i in range(16)]), np.mean([corr(L1, hw_in[:, i]) for i in range(16)])))
    res = {"N": N, "folds": K}
    for eta in (0.0, 1.0):
        P2 = C_LUT * (F2 + eta * G2).reshape(N, 16, 4).sum(2); P3 = C_ROUTE * (F3 + eta * G3).reshape(N, 16, 4).sum(2)
        rows = [("L3 cone raw", P3), ("L2 cone raw", P2),
                ("L3 | L1 scalar, in-sample", np.column_stack([resid_in(P3[:, i], L1) for i in range(16)])),
                ("L3 | input nibble HD, cross-fit", np.column_stack([resid_cross(P3[:, i], hw_in[:, i]) for i in range(16)])),
                ("L3 | 4 input bits, cross-fit", np.column_stack([resid_cross(P3[:, i], bits_in[:, 4 * i:4 * i + 4]) for i in range(16)])),
                ("L3 | 64 input bits, cross-fit", np.column_stack([resid_cross(P3[:, i], bits_in) for i in range(16)])),
                ("L3 | L2 same nibble, in-sample", np.column_stack([resid_in(P3[:, i], P2[:, i]) for i in range(16)])),
                ("L3 | L2 same nibble, cross-fit", np.column_stack([resid_cross(P3[:, i], P2[:, i]) for i in range(16)])),
                ("L2 | input nibble HD, cross-fit", np.column_stack([resid_cross(P2[:, i], hw_in[:, i]) for i in range(16)])),
                ("L2 | 4 input bits, cross-fit", np.column_stack([resid_cross(P2[:, i], bits_in[:, 4 * i:4 * i + 4]) for i in range(16)]))]
        print("\n  eta=%g   %-34s %7s %9s" % (eta, "trace", "nib@0", "mean rank")); e = {}
        for lab, P in rows:
            nb, mr, ranks = cpa_pernib(P, H, tk); e[lab] = {"nibbles": nb, "mean_rank": mr, "ranks": ranks}
            print("          %-34s %4d/16 %9.2f" % (lab, nb, mr))
        res["eta=%g" % eta] = e
    tag = "" if len(sys.argv) < 2 else "_" + os.path.basename(PRI.rstrip("/"))
    json.dump(res, open(os.path.join(OUT, "prince_register_models%s.json" % tag), "w"), indent=1); print("\nwrote prince_register_models%s.json" % tag)
if __name__ == "__main__":
    main()
