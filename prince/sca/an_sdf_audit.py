#!/usr/bin/env python3
# Description: Experiment E -- what timing does each annotation actually supply? The glitch content of a stream follows the
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import os
import re
from collections import Counter

import numpy as np

BUILD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "build"))
FILES = [("prince_cw305_l2_iopath.sdf", "L2   cell delays (IOPATH)"),
         ("prince_cw305_phys.sdf",      "L3   routing delays (INTERCONNECT)"),
         ("prince_cw305_full.sdf",      "FULL cells + routing")]

IOPATH = re.compile(r"\(IOPATH\s+\S+\s+\S+\s+\((\d+):")
INTER = re.compile(r"\(INTERCONNECT\s+\S+\s+\S+\s+\((\d+):")


def audit(path, label):
    txt = open(path).read()
    io = [int(m) for m in IOPATH.findall(txt)]
    ic = [int(m) for m in INTER.findall(txt)]
    print("=" * 76)
    print("%s   (%s)" % (label, os.path.basename(path)))
    print("=" * 76)
    for tag, vals in (("IOPATH  (cell)", io), ("INTERCONNECT (routing)", ic)):
        if not vals:
            print("  %-24s none" % tag)
            continue
        v = np.array(vals)
        c = Counter(vals)
        print("  %-24s %7d arcs, %5d distinct values, range %d..%d ps"
              % (tag, len(v), len(c), v.min(), v.max()))
        top = c.most_common(5)
        print("      most frequent: %s"
              % ", ".join("%d ps x%d (%.1f%%)" % (k, n, 100.0 * n / len(v))
                          for k, n in top))
        if len(c) <= 20:
            print("      all values: %s ps" % sorted(c))
        else:
            print("      percentiles 5/25/50/75/95: %s ps"
                  % [int(np.percentile(v, p)) for p in (5, 25, 50, 75, 95)])
            print("      zero-delay arcs: %d (%.1f%%)"
                  % ((v == 0).sum(), 100.0 * (v == 0).mean()))
    print()
    return io, ic


def main():
    got = {}
    for f, lab in FILES:
        p = os.path.join(BUILD, f)
        if not os.path.exists(p):
            print("MISSING %s" % p)
            continue
        got[f] = audit(p, lab)

    print("=" * 76)
    print("Against Table I of the letter (PRINCE column)")
    print("=" * 76)
    io = got.get("prince_cw305_l2_iopath.sdf", ([], []))[0]
    ic = got.get("prince_cw305_phys.sdf", ([], []))[1]
    if io:
        c = Counter(io)
        print("  distinct cell delays      claimed 14      measured %d %s"
              % (len(c), "OK" if len(c) == 14 else "<-- differs"))
        print("  most frequent cell delay  claimed 123 ps  measured %d ps %s"
              % (c.most_common(1)[0][0],
                 "OK" if c.most_common(1)[0][0] == 123 else "<-- differs"))
        print("  cell delay range          claimed 116-153 ps  measured %d-%d ps"
              % (min(io), max(io)))
    if ic:
        c = Counter(ic)
        print("  distinct routing delays   claimed 1100    measured %d %s"
              % (len(c), "OK" if len(c) == 1100 else "<-- differs"))
        print("  routing delay range       claimed 0-3730 ps   measured %d-%d ps %s"
              % (min(ic), max(ic),
                 "OK" if max(ic) == 3730 else "<-- differs"))

    print()
    print("  Spread available to open a glitch window at one cell:")
    if io:
        print("    cell annotation   : max-min = %4d ps over %d distinct values"
              % (max(io) - min(io), len(set(io))))
    if ic:
        print("    routing annotation: max-min = %4d ps over %d distinct values"
              % (max(ic) - min(ic), len(set(ic))))
        print("    Routing therefore supplies roughly %.0fx the arrival skew that"
              % ((max(ic) - min(ic)) / max(max(io) - min(io), 1)))
        print("    cell delay does, which is why the depth-2 cone glitches under")
        print("    routing timing and is glitch-free under cell timing.")


if __name__ == "__main__":
    main()
