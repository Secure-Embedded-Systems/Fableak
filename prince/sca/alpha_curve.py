#!/usr/bin/env python3
# Description: Turn the measured glitch-width histogram into an effective glitch-energy weight alpha, using the RC charging
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
import math

HIST = [(100, 14322), (200, 17541), (300, 15172), (400, 5528), (500, 478)]
TOTAL = sum(c for _, c in HIST)

TAU = 124.0

print("measured glitch-width distribution (n = %d consecutive-pair gaps)" % TOTAL)
print()
print("  width   count    share    1-e^(-w/tau)   alpha(w)=(.)^2   contribution")
eff = 0.0
cum = 0.0
rows = []
for w, c in HIST:
    share = c / TOTAL
    swing = 1.0 - math.exp(-w / TAU)
    a = swing * swing
    eff += share * a
    cum += share
    rows.append((w, c, share, swing, a))
    print("  %4d ps %7d  %6.1f%%      %6.3f          %6.3f         %6.4f"
          % (w, c, 100 * share, swing, a, share * a))
print()
print("  effective alpha (width-weighted mean) = %.3f" % eff)
print("  tau = %.0f ps (LUT6 IOPATH delay)" % TAU)
print()

print("sensitivity of effective alpha to the assumed tau:")
for tau in (60, 90, 124, 180, 250, 400):
    e = sum((c / TOTAL) * (1 - math.exp(-w / tau)) ** 2 for w, c in HIST)
    print("   tau = %3d ps  ->  alpha_eff = %.3f" % (tau, e))
print()

SWEEP = [(0.0, 15), (0.25, 15), (0.5, 15), (0.7, 10), (0.85, 6), (1.0, 3)]
print("first-round byte recovery vs alpha (AES vehicle, 15 identified bytes):")
for a, n in SWEEP:
    bar = "#" * n
    print("   alpha = %.2f  ->  %2d/15  %s" % (a, n, bar))
print()
lo = max(a for a, n in SWEEP if n == 15)
hi = min(a for a, n in SWEEP if n <= 3)
print("  full recovery holds for alpha <= %.2f; collapses by alpha = %.2f" % (lo, hi))
print("  measured alpha_eff = %.3f falls INSIDE the transition region," % eff)
print("  so the outcome is marginal and alpha must be reported as a parameter.")
