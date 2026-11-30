#!/usr/bin/env python3
# Description: Last-round CPA on the three layers, from per-net toggles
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
WIN = {"load": 0, "ark": 1, "r9": 2, "ct": 3}
NBOOT, NPERM = 200, 200
RNG = np.random.default_rng(20260727)


def load(dirname):
    fs = sorted(f for f in os.listdir(dirname) if f.endswith(".npz"))
    T2, T3, ct, pt = [], [], [], []
    for f in fs:
        d = np.load(os.path.join(dirname, f))
        c = str(d["ct"])
        if len(c) != 32:
            continue
        T2.append(d["T2"])
        T3.append(d["T3"])
        ct.append(c)
        pt.append(str(d["pt"]))
    return (np.array(T2, dtype=np.float64), np.array(T3, dtype=np.float64),
            np.array([list(bytes.fromhex(c)) for c in ct], dtype=np.uint8),
            np.array([list(bytes.fromhex(p)) for p in pt], dtype=np.uint8))


def weights(netmap_path):
    nm = json.load(open(netmap_path))
    keys = sorted(nm)
    w = {k: np.zeros(len(keys)) for k in ("l1_state", "l1_all", "l2", "l3")}
    for i, k in enumerate(keys):
        v = nm[k]
        if v["cell"] == "FF":
            w["l1_all"][i] = C_REG
            if v["net"].startswith("aes_core.sbb_i["):
                w["l1_state"][i] = C_REG
        else:
            w["l2"][i] = C_LUT if v["cell"] == "LUT" else C_CARRY
            w["l3"][i] = v["c_route"]
    return w


def hyp(ct, m):
    p = SR_SRC[m]
    g = np.arange(256, dtype=np.int64)[:, None]
    return HW[NP_INV[ct[:, m].astype(np.int64)[None, :] ^ g]
              ^ ct[:, p].astype(np.int64)[None, :]]


class Ranker:

    def __init__(self, ct, k10):
        self.k10 = np.frombuffer(bytes(k10), dtype=np.uint8).astype(np.intp)
        self.H = np.concatenate([hyp(ct, m) for m in range(16)], axis=0)
        self.H2 = self.H ** 2
        self.N = self.H.shape[1]

    def _rho_w(self, w, p):
        n = w.sum()
        wp = w * p
        Sx, Sxx = self.H @ w, self.H2 @ w
        Sxy = self.H @ wp
        Sy, Syy = wp.sum(), (wp * p).sum()
        num = n * Sxy - Sx * Sy
        den = np.sqrt(np.maximum(n * Sxx - Sx ** 2, 0) *
                      max(n * Syy - Sy ** 2, 0))
        den[den == 0] = np.inf
        return np.abs(num / den)

    def ranks_w(self, w, p):
        r = self._rho_w(w, p).reshape(16, 256)
        return [int(x) for x in
                (r > r[np.arange(16), self.k10][:, None]).sum(axis=1)]

    def nbytes_w(self, w, p):
        return int(sum(x == 0 for x in self.ranks_w(w, p)))

    @staticmethod
    def w_first(n, N):
        w = np.zeros(N)
        w[:n] = 1.0
        return w

    def w_sub(self, n):
        w = np.zeros(self.N)
        w[RNG.choice(self.N, n, replace=False)] = 1.0
        return w


def curve(rk, power, pts, nboot=None):
    nboot = NBOOT if nboot is None else nboot
    out = []
    for n in pts:
        ranks = rk.ranks_w(Ranker.w_first(n, rk.N), power)
        pt = int(sum(r == 0 for r in ranks))
        if n < rk.N:
            sub = [rk.nbytes_w(rk.w_sub(n), power) for _ in range(nboot)]
            lo = int(np.floor(np.percentile(sub, 2.5)))
            hi = int(np.ceil(np.percentile(sub, 97.5)))
            med = float(np.median(sub))
        else:                       # all the data: no resampling variability
            lo = hi = pt
            med = float(pt)
        out.append({"N": int(n), "bytes": pt, "mean_rank": float(np.mean(ranks)),
                    "lo": lo, "hi": hi, "sub_median": med, "ranks": ranks})
    return out


def null_level(rk, power):
    ones = np.ones(rk.N)
    vals = [rk.nbytes_w(ones, power[RNG.permutation(rk.N)]) for _ in range(NPERM)]
    return {"mean": float(np.mean(vals)), "max": int(np.max(vals)),
            "p95": float(np.percentile(vals, 95))}


def main():
    src = os.path.join(BASE, "data", "net_naive")
    if "--src" in sys.argv:
        src = sys.argv[sys.argv.index("--src") + 1]
    tag = os.path.basename(src.rstrip("/"))
    T2, T3, ct, pt = load(src)
    N = len(ct)
    w = weights(os.path.join(BASE, "netmap.json"))
    kf = None
    for f in sorted(os.listdir(src)):
        if f.endswith(".npz"):
            kf = str(np.load(os.path.join(src, f)).get("key", ""))
            break
    key = bytes.fromhex(kf) if kf and len(kf) == 32 else KEY_CW305
    k10 = key_expansion(key)[10]
    ci = WIN["ct"]

    layers = {
        "L1": T2[:, ci, :] @ w["l1_state"],    # 128 state FFs, glitch-free
        "L2": T2[:, ci, :] @ w["l2"],          # cell stream, cell weight
        "L3w": T2[:, ci, :] @ w["l3"],         # cell stream, route weight -- weight alone
        "L3": T3[:, ci, :] @ w["l3"],          # route stream, route weight -- the real L3
        "L3s": T3[:, ci, :] @ w["l2"],         # route stream, cell weight  -- stream alone
        "L3flat": T3[:, ci, :] @ (16428.0 * (w["l3"] > 0)),   # route stream, flat median
        "L1all": T2[:, ci, :] @ w["l1_all"],   # unscoped register set, for contrast
    }
    rk = Ranker(ct, k10)
    pts = [n for n in (20, 30, 50, 75, 100, 150, 200, 300, 400, 500, 700, 1000)
           if n <= N] or [N]

    print(f"{tag}: N={N}  window ct=[2570,2590) ns  key={key.hex()}  k10={k10.hex()}")
    print(f"state-register nets: {(w['l1_state']!=0).sum()}  "
          f"all FFs: {(w['l1_all']!=0).sum()}  comb: {(w['l2']!=0).sum()}")
    HEAD = ("L1", "L2", "L3")
    res, nulls = {}, {}
    for name, p in layers.items():
        res[name] = curve(rk, p, pts if name in HEAD else pts[-1:],
                          NBOOT if name in HEAD else 60)
        nulls[name] = null_level(rk, p)
        f = res[name][-1]
        print(f"  {name:6s}: {f['bytes']:2d}/16  [{f['lo']},{f['hi']}]  "
              f"mean rank {f['mean_rank']:6.2f}   null {nulls[name]['mean']:.2f} "
              f"(max {nulls[name]['max']})")

    true_hd = np.zeros(N)
    for m in range(16):
        p = SR_SRC[m]
        true_hd += HW[NP_INV[ct[:, m].astype(np.int64) ^ k10[m]] ^ ct[:, p].astype(np.int64)]
    for name in ("L1", "L1all"):
        r = np.corrcoef(layers[name], true_hd)[0, 1]
        print(f"  corr({name}, true total state HD) = {r:.4f}"
              + ("   <- gate: must approach 1.0" if name == "L1" else ""))
    print("\n  2x2, bytes at rank 1:            cell weight   route weight")
    b = {k: res[k][-1]["bytes"] for k in ("L2", "L3w", "L3s", "L3")}
    print(f"    cell-delay stream  (L2 / L3w)      {b['L2']:2d}/16        {b['L3w']:2d}/16")
    print(f"    route-delay stream (L3s / L3)      {b['L3s']:2d}/16        {b['L3']:2d}/16")
    print(f"    -> weight effect {b['L3w']-b['L2']:+d} bytes, "
          f"stream effect {b['L3s']-b['L2']:+d} bytes")

    dst = os.path.join(HERE, "analyze_layers.json" if tag == "net_naive"
                       else f"analyze_layers_{tag}.json")
    json.dump({"attack": "last-round CPA, per-net weighting",
               "window_ns": [2570, 2590], "N": int(N), "k10": k10.hex(),
               "nboot": NBOOT, "curves": res, "null": nulls,
               "corr_true_hd": {n: float(np.corrcoef(layers[n], true_hd)[0, 1])
                                for n in layers}},
              open(dst, "w"), indent=1)
    print("wrote", dst)


if __name__ == "__main__":
    main()
