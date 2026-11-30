#!/usr/bin/env python3
# Description: Merge the cell-timing (IOPATH) and routing-timing (INTERCONNECT) SDFs into a single annotation
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys
l2, l3, out = sys.argv[1], sys.argv[2], sys.argv[3]
a = open(l2).read().rstrip()
b = open(l3).read()
assert a.endswith(")"), "L2 SDF does not end with a closing paren"
a = a[:-1]                                   # drop the DELAYFILE close
i = b.index("  (CELL")                       # keep only L3's CELL blocks
body = b[i:].rstrip()
assert body.endswith(")")
body = body[:-1]
open(out, "w").write(a + body + ")\n")
print("merged -> %s  (IOPATH=%d  INTERCONNECT=%d)"
      % (out, open(out).read().count("(IOPATH"), open(out).read().count("(INTERCONNECT")))
