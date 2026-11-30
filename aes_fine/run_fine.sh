#!/usr/bin/env bash
# Description: Run the AES 100 ps capture campaign
# Authors: Dillibabu Shanmugam, Patrick Schaumont
# Affiliation: WPI
W=/media/dillibabu/PortableSSD/code/MX_SE_SCA/aes_fine_2026-09-23
echo "[$(date +%H:%M:%S)] start"; cd $W/sca
xargs -P 12 -L1 bash -c 'python3 worker_fine.py "$0" "$1" ../data /dev/shm' < pts_1000.txt 2> ../data/campaign.err
echo "[$(date +%H:%M:%S)] DONE $(ls $W/data/f*.npz | wc -l) traces"
