#!/usr/bin/env python3
# Description: Map logical PLcore cells to the nets they drive in the fasm2bels netlist
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")
ROUTED = os.path.join(BUILD, "prince_cw305_routed.json")
NETLIST = os.path.join(BUILD, "prince_cw305_phys.v")

tag = sys.argv[1] if len(sys.argv) > 1 else "LS0_"
out_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BUILD, "netmap_%s.json" % tag.strip("_"))

# ---- logical cell -> (site, belword) --------------------------------------
routed = json.load(open(ROUTED))
cells = routed["modules"]["top"]["cells"]
log2bel = {}
for name, c in cells.items():
    bel = c.get("attributes", {}).get("NEXTPNR_BEL", "")
    if "SLICE_" in bel:
        log2bel[name] = bel.rsplit("/", 1)

tok = re.compile(r"([A-Za-z0-9_$.:]*SLICE_X\d+Y\d+_[A-D]LUT)\b")
part = re.compile(r"(SLICE_X\d+Y\d+)_([A-D])LUT")
phys = {}
for line in open(NETLIST):
    for iname in tok.findall(line):
        m = part.search(iname)
        phys[(m.group(1), m.group(2))] = iname

# ---- per-instance output nets ----------------------------------------------
src = open(NETLIST).read()
inst_nets = {}
for m in re.finditer(r"\)\s*(\S*SLICE_X\d+Y\d+_[A-D]LUT)\s*\((.*?)\);", src, re.S):
    iname, body = m.group(1), m.group(2)
    d = {}
    for pm in re.finditer(r"\.(O5|O6)\(\s*([^)]*?)\s*\)", body):
        d[pm.group(1)] = pm.group(2)
    inst_nets[iname] = d

# ---- resolve every LS0_<i> --------------------------------------------------
netmap = {}
missing = []
for name, (site, belword) in log2bel.items():
    base = name.rsplit(".", 1)[-1]
    if not base.startswith(tag):
        continue
    idx_s = base[len(tag):]
    if not idx_s.isdigit():
        continue
    idx = int(idx_s)
    letter = belword[0]
    pin = "O6" if "6LUT" in belword else "O5"
    iname = phys.get((site, letter))
    net = inst_nets.get(iname, {}).get(pin) if iname else None
    if net is None or net.startswith("1'b"):
        missing.append((idx, name, site, belword, iname, net))
        continue
    netmap[idx] = {"net": net, "inst": iname, "pin": pin,
                   "site": site, "bel": belword, "logical": name}

json.dump({"tag": tag, "count": len(netmap), "map": netmap}, open(out_path, "w"), indent=1)
print("tag %-6s resolved %d/%d  -> %s" % (tag, len(netmap), len(netmap) + len(missing), out_path))
if missing:
    print("  unresolved:", missing[:5])

keyfile = out_path.replace(".json", "_keys.txt")
with open(keyfile, "w") as fh:
    for i in sorted(netmap):
        fh.write(netmap[i]["net"] + "\n")
print("  keyfile:", keyfile)
