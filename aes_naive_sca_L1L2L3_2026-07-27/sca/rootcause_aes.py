#!/usr/bin/env python3
# Description: Root cause of the AES routed leak, Sec. III-B
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os, re, sys, json, glob, gzip, collections, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
M = os.environ.get("FABLEAK_ROOT", os.path.dirname(BASE)); FLOW = os.path.join(BASE, "flow"); FINE = os.path.join(M, "aes_fine")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(M, "prince", "sca"))
from aescore import KEY_CW305, key_expansion, SR_SRC, HW, NP_INV, corr_rows
from common_n1000 import welch_all
import netpower
out = []
def say(*a): s = " ".join(str(x) for x in a); print(s); out.append(s)
nm = json.load(open(os.path.join(BASE, "netmap.json"))); keys = sorted(nm); kidx = {k: i for i, k in enumerate(keys)}
arch = np.load(os.path.join(BASE, "data", "rounds_archive.npz"), allow_pickle=True)
k10 = np.frombuffer(key_expansion(KEY_CW305)[10], dtype=np.uint8).astype(int); g = np.arange(256)[:, None]
def parts(ct): return np.stack([((NP_INV[ct[:, m] ^ k10[m]] ^ ct[:, SR_SRC[m]]) >> b) & 1 for m in range(16) for b in range(8)], 1).astype(float)
def hyps(ct): return [HW[NP_INV[ct[:, m][None, :] ^ g] ^ ct[:, SR_SRC[m]][None, :]].astype(float) for m in range(16)]
ctA = np.array([[int(c[2*i:2*i+2], 16) for i in range(16)] for c in arch["ct"]]); BA = parts(ctA); HA = hyps(ctA)
pn = os.path.join(HERE, "pernet_window11_l3.json")
if "--recompute" in sys.argv or not os.path.exists(pn):
    T3 = arch["T3"][:, 11, :].astype(float); rows = []
    for i, k in enumerate(keys):
        x = T3[:, i]
        if x.std() == 0: continue
        tv = welch_all(x, BA); j = int(tv.argmax()); best = (0, -1, -1, 0)
        for m in range(16):
            c = corr_rows(HA[m], x); r = c[k10[m]]
            if r > best[0]: best = (float(r), m, int((c > r).sum()), float(np.delete(c, k10[m]).max()))
        rows.append({"site": k, "cell": nm[k]["cell"], "rtl": nm[k]["net"], "mean_toggles": float(x.mean()), "t": float(tv.max()), "part_byte": j // 8, "part_bit": j % 8, "cpa_byte": best[1], "r_true": best[0], "rank": best[2], "r_wrong_max": best[3]})
    rows.sort(key=lambda r: -r["t"]); json.dump(rows, open(pn, "w"))
per = json.load(open(pn)); perk = {p["site"]: p for p in per}
det = [p for p in per if p["t"] > 4.5]; say("1. window 11, route-delay run, N=%d: %d nets above |t|=4.5 (%s)" % (len(ctA), len(det), dict(collections.Counter(p["cell"] for p in det))))
# ---- 2. trace-0 toggle times
W0, W1 = 2570000, 2590000
def toggles(path):
    f = gzip.open(path, "rt"); col = netpower.scan_header(f, kidx); c2k = {c: keys[i] for c, i in col.items()}; t = 0; times = collections.defaultdict(list)
    for line in f:
        if line.startswith("#"): t = int(line[1:]); continue
        if t < W0 or t >= W1: continue
        ch = line[0]
        code = line[1:].strip() if ch in "01xz" else (line.split()[1] if ch == "b" and " " in line else None)
        k = c2k.get(code)
        if k: times[k].append(t - W0)
    return times
tog = {"route": toggles(os.path.join(FINE, "trace0_routedelay.vcd.gz")), "cell": toggles(os.path.join(FINE, "trace0_celldelay.vcd.gz"))}
for run in ("route", "cell"):
    ft = {c: [v[0] for k, v in tog[run].items() if nm[k]["cell"] == c] for c in ("FF", "LUT", "CARRY4")}
    say("2. trace 0, %s run: first toggle after the edge, median ps: %s" % (run, {c: int(np.median(v)) for c, v in ft.items() if v}))
# ---- 3. partition -> state register
T2 = arch["T2"][:, 11, :].astype(float); mp = {}
for k, v in nm.items():
    if v["cell"] == "FF" and v["net"].startswith("aes_core.sbb_i"):
        x = T2[:, kidx[k]]; c = np.array([np.corrcoef(x, BA[:, j])[0, 1] if BA[:, j].std() > 0 else 0 for j in range(128)]); j = int(c.argmax()); mp[j] = (int(re.search(r"\[(\d+)\]", v["net"]).group(1)), k, float(c[j]))
say("3. transition bit -> state register: %d of 128 exact (corr = 1)" % sum(v[2] > 0.999 for v in mp.values()))
# ---- 4. fine bins
D = [np.load(f, allow_pickle=True) for f in sorted(glob.glob(os.path.join(FINE, "data", "f*.npz")))]
L3 = np.array([d["L3"] for d in D], float); ctF = np.array([[int(str(d["ct"])[2*i:2*i+2], 16) for i in range(16)] for d in D]); BF = parts(ctF)
say("4. L3 per bin, max |t| and its transition bit:")
lead = {}
for b in range(0, 10):
    x = L3[:, b]
    if x.std() == 0: continue
    tv = welch_all(x, BF); j = int(tv.argmax()); lead[b] = j; say("   %.1f ns: |t| %5.1f  byte %d bit %d -> sbb_i[%d]" % (0.1 * b, tv[j], j // 8, j % 8, mp[j][0]))
# ---- 5. backtrace the 0.4 ns bit
sdf = open(os.path.join(FLOW, "cw305_sdfrun_phys.sdf")).read(); iop = open(os.path.join(FLOW, "cw305_sdfrun_l2_iopath.sdf")).read(); src = open(os.path.join(FLOW, "cw305_sdfrun_phys.v")).read()
arcs_all = re.findall(r"\(INTERCONNECT (\S+) (\S+) \((\d+):", sdf)
outnet = {m.group(1): dict(re.findall(r"\.(O[56])\(([^)]*)\)", m.group(2))) for m in re.finditer(r"\)\s+(\S+_SLICE_\S+LUT)\s+\(((?:.|\n)*?)\);", src)}
def qpin(site):
    s = re.match(r"SLICE_(X\d+Y\d+)_([A-D])(5?)Q", site); return "SLICE_%s_%s%s_FDRE.Q" % (s.group(1), s.group(2), "5" if s.group(3) else "")
for b in (4, 5, 6):
    j = lead[b]; reg, site, _ = mp[j]; q = qpin(site); arcs = sorted(set((d, int(ps)) for s, d, ps in arcs_all if s.endswith(q)), key=lambda x: (x[1], x[0]))
    say("5. bin %.1f ns <- sbb_i[%d] at %s: %d routes, delays %s ps" % (0.1 * b, reg, site, len(arcs), [ps for _, ps in arcs]))
    nets = []
    for d, ps in arcs:
        if not (100 * b <= ps < 100 * (b + 1)): continue
        inst, pin = d.split("."); io = re.search(r"\(INSTANCE %s\)\s*\(DELAY \(ABSOLUTE((?:.|\n)*?)\)\)" % re.escape(inst), iop)
        ioarcs = {(p, o): int(v) for p, o, v in re.findall(r"\(IOPATH (\w+) (O\d) \((\d+):", io.group(1))} if io else {}
        for o, net in outnet.get(inst, {}).items():
            k = "SLICE_" + net.split("_SLICE_")[1]
            if k not in nm or k in [n for n, _ in nets]: continue
            nets.append((k, ps)); p = perk.get(k)
            say("   %d ps -> %s.%s -> %s: net %s, %d wires, %d PIPs, route load %.0f, IOPATH %s ps; window |t| %s, byte %s rank %s; trace-0 toggles %s" % (ps, inst.split("_SLICE_")[1], pin, o, k, nm[k]["wires"], nm[k]["pips"], nm[k]["c_route"], ioarcs.get((pin, o), "-"), ("%.1f" % p["t"]) if p else "n/a", p["cpa_byte"] if p else "-", p["rank"] if p else "-", tog["route"].get(k)))
    flip = BF[:, j] > 0; x = L3[:, b]
    say("   closure: wires %d, PIPs %d, route load %.0f; mean L3 at %.1f ns: flip %.0f, no flip %.0f, difference %.0f (%d flips of %d)" % (sum(nm[k]["wires"] for k, _ in nets), sum(nm[k]["pips"] for k, _ in nets), sum(nm[k]["c_route"] for k, _ in nets), 0.1 * b, x[flip].mean(), x[~flip].mean(), x[flip].mean() - x[~flip].mean(), flip.sum(), len(flip)))
inst = {}; drv = {}
for m in re.finditer(r"^\s*(LUT6_2|LUT\d|FDRE|FDSE|CARRY4|MUXF7|MUXF8)\s+#\((?:.|\n)*?\)\s+(\S+)\s+\(((?:.|\n)*?)\);", src, re.M):
    typ, name, body = m.group(1), m.group(2), m.group(3); pins = dict(re.findall(r"\.(\w+)\(([^)]*)\)", body)); inst[name] = (typ, pins)
    for pin, net in pins.items():
        if pin in ("O5", "O6", "Q", "O", "CO"): drv[net] = (name, pin)
full_of = {("SLICE_" + n.split("_SLICE_", 1)[1]): n for _, (t, p) in inst.items() for n in p.values() if "_SLICE_" in n}
iopmax = {c.group(1): max(int(x) for x in re.findall(r"\(IOPATH \w+ \w+ \((\d+):", c.group(2))) for c in re.finditer(r"\(INSTANCE (\S+)\)\s*\(DELAY \(ABSOLUTE((?:.|\n)*?)\)\)", iop) if "IOPATH" in c.group(2)}
lvl1 = 0; traced = 0; io1 = []; late = []
for p in det:
    if p["cell"] == "FF": continue
    d = drv.get(full_of.get(p["site"]))
    if not d: continue
    traced += 1; name, pin = d; typ, pins = inst[name]
    ins = [n for q, n in pins.items() if q.startswith("I") and "_SLICE_" in n]; regs = [n for n in ins if drv.get(n) and inst[drv[n][0]][0] in ("FDRE", "FDSE") and nm.get("SLICE_" + n.split("_SLICE_")[1], {}).get("net", "").startswith("aes_core.sbb_i")]
    if ins and len(regs) == len(ins): lvl1 += 1; io1.append(iopmax.get(name, 0))
    else: late += tog["route"].get(p["site"], [])
say("6. detected routed nets traced: %d; fed by state registers alone: %d (driver IOPATH %d to %d ps); deeper nets toggle in trace 0 up to %.1f ns" % (traced, lvl1, min(io1), max(io1), max(late) / 1000))
open(os.path.join(HERE, "rootcause_report.txt"), "w").write("\n".join(out) + "\n"); print("wrote sca/rootcause_report.txt")
