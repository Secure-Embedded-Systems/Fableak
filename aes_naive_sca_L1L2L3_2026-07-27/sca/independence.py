#!/usr/bin/env python3
# Description: Is the routed layer a channel of its own, or the register layer seen through wires? The last-round window
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from aescore import (KEY_CW305, key_expansion, SR_SRC, HW, NP_INV,
                     corr_rows, rank_of)                              # noqa

C_REG, C_LUT, C_CARRY = 0.77, 1.0, 2.90
CT = 3          # window index of [2570, 2590) ns


def weights(path):
    nm = json.load(open(path))
    keys = sorted(nm)
    z = lambda: np.zeros(len(keys))
    w = {"l1": z(), "l2": z(), "l3": z()}
    for i, k in enumerate(keys):
        v = nm[k]
        if v["cell"] == "FF":
            if v["net"].startswith("aes_core.sbb_i["):
                w["l1"][i] = C_REG
        else:
            w["l2"][i] = C_LUT if v["cell"] == "LUT" else C_CARRY
            w["l3"][i] = v["c_route"]
    return w


def load(src):
    T2, T3, ct = [], [], []
    for f in sorted(os.listdir(src)):
        if not f.endswith(".npz"):
            continue
        d = np.load(os.path.join(src, f))
        c = str(d["ct"])
        if len(c) != 32:
            continue
        T2.append(d["T2"][CT])
        T3.append(d["T3"][CT])
        ct.append(c)
    return (np.array(T2, float), np.array(T3, float),
            np.array([list(bytes.fromhex(c)) for c in ct], np.uint8))


def resid(y, X):
    X = np.column_stack([np.ones(len(y)), np.asarray(X).reshape(len(y), -1)])
    return y - X @ np.linalg.lstsq(X, y, rcond=None)[0]


def main():
    src = os.path.join(BASE, "data", "net_naive")
    if "--src" in sys.argv:
        src = sys.argv[sys.argv.index("--src") + 1]
    tag = os.path.basename(src.rstrip("/"))
    T2, T3, ct = load(src)
    N = len(ct)
    w = weights(os.path.join(BASE, "netmap.json"))
    kf = ""
    for f in sorted(os.listdir(src)):
        if f.endswith(".npz"):
            kf = str(np.load(os.path.join(src, f)).get("key", ""))
            break
    key = bytes.fromhex(kf) if len(kf) == 32 else KEY_CW305
    k10 = key_expansion(key)[10]
    g = np.arange(256, dtype=np.int64)[:, None]
    H = [HW[NP_INV[ct[:, m].astype(np.int64)[None, :] ^ g]
            ^ ct[:, SR_SRC[m]].astype(np.int64)[None, :]] for m in range(16)]
    HD16 = np.column_stack(
        [HW[NP_INV[ct[:, m].astype(np.int64) ^ k10[m]] ^ ct[:, SR_SRC[m]].astype(np.int64)]
         for m in range(16)])

    L1 = T2 @ w["l1"]
    L2 = T2 @ w["l2"]
    L3 = T3 @ w["l3"]          # route-delay stream, route weight
    L3w = T2 @ w["l3"]

    def cpa(p):
        r = [rank_of(corr_rows(H[m], p), k10[m]) for m in range(16)]
        return int(sum(x == 0 for x in r)), float(np.mean(r))

    rows = [
        ("L1  (128 state FFs)",            L1,   None),
        ("L2  raw",                        L2,   None),
        ("L2  | L1",                       L2,   L1),
        ("L3  raw  (route-delay stream)",  L3,   None),
        ("L3  | L1",                       L3,   L1),
        ("L3w raw  (cell-delay stream)",   L3w,  None),
        ("L3w | L1",                       L3w,  L1),
        ("L1  | L3   (reverse direction)", L1,   L3),
    ]
    print(f"{tag}: N={N}  key={key.hex()}  window [2570,2590) ns\n")
    print(f"  corr(L1, L3)  = {abs(np.corrcoef(L1, L3)[0, 1]):.4f}")
    print(f"  corr(L1, L2)  = {abs(np.corrcoef(L1, L2)[0, 1]):.4f}")
    print(f"  corr(L1, L3w) = {abs(np.corrcoef(L1, L3w)[0, 1]):.4f}\n")
    print(f"  {'trace':34s} {'bytes':>6s} {'mean rank':>10s}")
    out = {}
    for lab, y, nz in rows:
        p = y if nz is None else resid(y, nz)
        b, mr = cpa(p)
        out[lab] = {"bytes": b, "mean_rank": mr}
        print(f"  {lab:34s} {b:3d}/16 {mr:12.2f}")

    b, mr = cpa(resid(L3, HD16))
    out["L3 | HD16 (not a recovery test)"] = {"bytes": b, "mean_rank": mr}
    print(f"\n  L3 | HD16 gives {b}/16 at mean rank {mr:.0f} -- regressing out the "
          f"true-key\n  predictors forces the correct guess to zero correlation, so "
          f"this is a\n  detection statistic, not a recovery one.")

    from analyze_layers import Ranker
    rk = Ranker(ct, k10)
    PTS = [20, 30, 50, 75, 100, 150, 200, 300, 400, 500, 700, 1000]
    curves = {}
    for lab, y, nz in (("L1", L1, None), ("L2", L2, None), ("L3", L3, None),
                       ("L3|L1", L3, L1), ("L2|L1", L2, L1)):
        pts = []
        for n in PTS:
            w = np.zeros(rk.N)
            w[:n] = 1.0
            v = y[:n] if nz is None else resid(y[:n], np.asarray(nz)[:n])
            full = np.zeros(rk.N)
            full[:n] = v
            pts.append({"N": n, "bytes": rk.nbytes_w(w, full)})
        curves[lab] = pts
        print(f"  {lab:6s} " + " ".join(f"{q['bytes']:2d}" for q in pts))
    out["curves"] = curves

    dst = os.path.join(HERE, "independence.json" if tag == "net_naive"
                       else f"independence_{tag}.json")
    json.dump({"N": int(N), "window_ns": [2570, 2590],
               "corr_L1_L3": float(abs(np.corrcoef(L1, L3)[0, 1])),
               "corr_L1_L2": float(abs(np.corrcoef(L1, L2)[0, 1])),
               "corr_L1_L3w": float(abs(np.corrcoef(L1, L3w)[0, 1])),
               "results": out}, open(dst, "w"), indent=1)
    print("\nwrote", dst)


if __name__ == "__main__":
    main()
