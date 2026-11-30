#!/usr/bin/env python3
# Description: Effective glitch energy weight, computed from a stored campaign's width histogram
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import sys
import numpy as np

path = sys.argv[1]
tau = float(sys.argv[2]) if len(sys.argv) > 2 else 124.0
W = np.load(path)["widths"].astype(float)
b = np.arange(len(W))
w = 100.0 * b                      # bin index -> width in ps
m = (b > 0) & (W > 0)
tot = W[m].sum()
a = (1.0 - np.exp(-w[m] / tau)) ** 2
eff = float((W[m] * a).sum() / tot)

print("campaign      : %s" % path)
print("gaps counted  : %d   bins populated: %d   widest: %d ps"
      % (tot, m.sum(), int(w[m].max())))
print("tau           : %.0f ps" % tau)
print("median width  : %d ps"
      % w[m][np.searchsorted(np.cumsum(W[m]), tot / 2.0)])
print("alpha_eff     : %.3f" % eff)
for t in (90, 124, 180, 250):
    e = float((W[m] * (1 - np.exp(-w[m] / t)) ** 2).sum() / tot)
    print("   tau=%3d ps -> alpha_eff = %.3f" % (t, e))
