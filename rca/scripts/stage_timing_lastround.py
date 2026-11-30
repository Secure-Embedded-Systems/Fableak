#!/usr/bin/env python3
# Description: assign every net of AES-P1 to an AES operation from its register support, then time the transitions of each operation in the final-round cycle
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import re, json, os, collections
import numpy as np
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); AES = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27"); FLOW = os.path.join(M, "aes_naive_sca_L1L2L3_2026-07-27/flow")
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(os.path.dirname(HERE), "results")
nm = json.load(open(os.path.join(AES, "netmap.json"))); tog = json.load(open(os.path.join(AES, "sca/trace0_toggle_times_w11.json")))
src = open(os.path.join(FLOW, "cw305_sdfrun_phys.v")).read()
short = lambda n: "SLICE_" + n.split("_SLICE_", 1)[1] if "_SLICE_" in n else n
toks = lambda s: [t for t in re.split(r"[{},\s]+", s) if t and not re.match(r"^\d+'", t)]
drv = {}; typ_of = {}
for m in re.finditer(r"^\s*(LUT6_2|LUT\d|FDRE|FDSE|CARRY4|MUXF7|MUXF8)\s+#\((?:.|\n)*?\)\s+(\S+)\s+\(((?:.|\n)*?)\);", src, re.M):
    typ, name, body = m.group(1), m.group(2), m.group(3); pins = dict(re.findall(r"\.(\w+)\(([^)]*)\)", body))
    outs = [n for p in ("O5", "O6", "Q", "O", "CO") if p in pins for n in toks(pins[p])]
    ins = [n for p, v in pins.items() if p not in ("O5", "O6", "Q", "O", "CO", "C", "CE", "R", "S" if typ in ("FDRE", "FDSE") else "_") for n in toks(v)]
    for o in outs: drv[o] = (typ, ins)
def regclass(net):                                                    # class of one register output
    n = nm.get(short(net), {}).get("net", "")
    m = re.search(r"aes_core\.sbb_i\[(\d+)\]", n)
    if m: return "S%d" % (int(m.group(1)) // 8)
    if re.search(r"ks_inst|ks_val|ks_o|Rcon", n): return "K"
    if re.search(r"aes_core", n): return "C"
    return "O"
memo = {}
def support(net):
    if net in memo: return memo[net]
    memo[net] = frozenset()                                            # guard against loops
    d = drv.get(net)
    if d is None: r = frozenset()
    elif d[0] in ("FDRE", "FDSE"): r = frozenset([regclass(net)])
    else:
        r = frozenset().union(*[support(i) for i in d[1]]) if d[1] else frozenset()
    memo[net] = r; return r
import sys; sys.setrecursionlimit(100000)
full_of = {short(n): n for n in drv}
def op(key):
    full = full_of.get(key)
    if full is None: return "other"
    if drv[full][0] in ("FDRE", "FDSE"):
        c = regclass(full); return {"K": "key register", "C": "control register", "O": "ciphertext and other registers"}.get(c, "state register")
    s = support(full); st = {x for x in s if x[0] == "S"}; k = "K" in s
    if st and not k: return "SubBytes" if len(st) == 1 else "ShiftRows and MixColumns"
    if st and k: return "AddRoundKey"
    if k: return "key schedule"
    return "other"
ORDER = ["state register", "key register", "ciphertext and other registers", "control register", "SubBytes", "ShiftRows and MixColumns", "AddRoundKey", "key schedule", "other"]
out = {}
for run in ("route", "cell"):
    T = collections.defaultdict(list); NN = collections.Counter()
    for key, v in tog[run].items(): T[op(key)] += v["times_ps"]; NN[op(key)] += 1
    out[run] = {}
    print("\n%s-delay run, trace 0, final-round cycle: transitions per operation" % ("interconnect" if run == "route" else "cell"))
    print("%-32s %5s %6s %7s %7s %7s   per 5 ns sample" % ("operation", "nets", "trans", "first", "median", "last"))
    for o in ORDER:
        if o not in T: continue
        a = np.array(T[o]); q = np.histogram(a, bins=[0, 5000, 10000, 15000, 20000])[0]
        out[run][o] = {"nets": NN[o], "times_ps": [int(x) for x in a]}
        print("%-32s %5d %6d %7d %7d %7d   %s" % (o, NN[o], len(a), a.min(), np.median(a), a.max(), list(q)))
json.dump(out, open(os.path.join(RES, "stage_timing_lastround.json"), "w"))
cnt = collections.Counter(op(k) for k in nm); print("\nall nets by operation:", dict(cnt))
