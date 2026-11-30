#!/usr/bin/env python3
# Description: add OLOGIC ZINV_T1 where a tristate control is routed to T1 in a nextpnr-xilinx FASM
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import re, sys
src, dst = sys.argv[1], sys.argv[2]; lines = open(src).read().splitlines(); have = set(lines); add = []
routed_t = {(m.group(1), m.group(2)) for l in lines for m in [re.match(r"^(\w+)\.IOI_OLOGIC(\d)_T1\.", l)] if m}
for l in lines:
    m = re.match(r"^(\w+)\.OLOGIC_Y(\d)\.OSERDES\.DATA_RATE_TQ\.BUF$", l)
    if m and (m.group(1), m.group(2)) in routed_t and "%s.OLOGIC_Y%s.ZINV_T1" % m.groups() not in have: add.append("%s.OLOGIC_Y%s.ZINV_T1" % m.groups())
open(dst, "w").write("\n".join(lines + add) + "\n"); print("added", len(add), "ZINV_T1 features:", add)
