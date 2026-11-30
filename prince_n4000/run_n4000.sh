#!/usr/bin/env bash
# Description: PRINCE route-delay (L3) campaigns to N=4000 on both placements, same key and plaintext stream (seed 20260731;
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
M=/media/dillibabu/PortableSSD/code/MX_SE_SCA; W=$M/prince_n4000_2026-09-22
log(){ echo "[$(date +%H:%M:%S)] $*"; }
for s in 1 2; do
  if [ $s = 1 ]; then P=$M/prince_cw305_2026-07-30; else P=$M/prince_cw305_seed2_2026-09-21; fi
  log "seed $s start"
  (cd $P/build && python3 ../sca/campaign_n1000.py --sim ./cvcsim_l3 --n 4000 --out $W/seed$s/n4000_l3.npz -j 12 > $W/seed$s/campaign.log 2>&1)
  log "seed $s done: $(ls -la $W/seed$s/n4000_l3.npz | awk '{print $5}') bytes"
done
log "DONE"
