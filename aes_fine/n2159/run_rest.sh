#!/usr/bin/env bash
# Simulate the 1159 Table I plaintexts not in the 1000-trace fine campaign, 100 ps bins (same worker, same binaries)
cd /media/dillibabu/PortableSSD/code/MX_SE_SCA/aes_fine_2026-09-23/sca
echo "[$(date +%H:%M:%S)] start"
xargs -P 10 -L1 bash -c 'python3 worker_fine.py "$0" "$1" /media/dillibabu/PortableSSD/code/MX_SE_SCA/fableak_fig5_n2159_2026-11-20/data /dev/shm' < /media/dillibabu/PortableSSD/code/MX_SE_SCA/fableak_fig5_n2159_2026-11-20/pts_rest.txt 2> /media/dillibabu/PortableSSD/code/MX_SE_SCA/fableak_fig5_n2159_2026-11-20/campaign.err
echo "[$(date +%H:%M:%S)] DONE $(ls /media/dillibabu/PortableSSD/code/MX_SE_SCA/fableak_fig5_n2159_2026-11-20/data/f0*.npz | wc -l) traces"
