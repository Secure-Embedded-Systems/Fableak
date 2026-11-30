Description: FabLeak flow tool versions (verified on this machine, 2026-09-21)
Authors: Dillibabu Shanmugam, Patrick Schaumont
Affiliation: WPI

# FabLeak flow tool versions (verified on this machine, 2026-09-21)

| Tool | Version / commit | Path |
|---|---|---|
| yosys | 0.65+7 (git 2046a23a2), oss-cad-suite 20260513 | /home/dillibabu/oss-cad-suite/bin/yosys |
| nextpnr-xilinx | 3f71a73 (2026-03-28) | /media/dillibabu/PortableSSD/tools/PQC/tools/nextpnr-xilinx/build/nextpnr-xilinx |
| prjxray-db (artix7) | 381966a (2025-06-05) | $NPX/xilinx/external/prjxray-db/artix7 |
| prjxray (fasm2frames, xc7frames2bit) | c9f02d85 (2025-06-05) | /home/dillibabu/prjxray |
| fasm2bels | f4pga-xc-fasm2bels (master snapshot; conda env f4pga_xc_fasm2bels) | /media/dillibabu/PortableSSD/backup_folders/Desktop/Experiments/f4pga-xc-fasm2bels-master |
| CVC | OSS_CVC 7.00b (2014-07-07) | /usr/local/bin/cvc64 |
| Vivado (reference only, not in the open flow) | 2020.2 | /tools/Xilinx/Vivado/2020.2 |

Source of truth: prince_cw305_2026-07-30/flow/run_flow.sh and run_fasm2bels.sh.
Environment block appended to ~/.bashrc (FABLEAK_*, NPX, XRAY, PRJXRAY_DB, CVC).
