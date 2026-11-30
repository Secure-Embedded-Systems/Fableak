# FabLeak root-cause analysis, AES-P1 and PRINCE-P1, 2026-11-15

Where the key information of the L2 and L3 models comes from, per AES operation and per measured sample.
Read `rca.md` first.

Only the two `model_vs_measured_map` figures use the FPGA measurement. Every other figure and table is simulation, binned at 4 samples per clock cycle to match the capture rate.

## Contents

| Path | What |
|---|---|
| `rca.md` | Findings, tables, method and limits |
| `figures/rca_sample_heatmap_2026-11-15.pdf` | Paper-size heat map, simulation only: activity per layer, operation and sample (4 per clock cycle), with correlation column |
| `figures/rca_ops_heatmap_2026-11-15.pdf` | Functional transitions against glitches per operation |
| `figures/activity_map_lastround_2026-11-15.pdf` | Simulated activity per sample, samples 40 to 60 |
| `figures/activity_map_lastround_s45_s52_2026-11-15.pdf` | Same, last two cycles only |
| `figures/model_vs_measured_map_lastround_2026-11-15.pdf` | Correlation of the estimates with the measured samples, zoom on the last rounds |
| `figures/model_vs_measured_map_2026-11-13.pdf` | Same, all cycles and samples (from 2026-11-13) |
| `figures/rca_prince_sample_heatmap_2026-11-15.pdf` | PRINCE, paper-size heat map, simulation only: activity per layer, stage and sample (4 per clock cycle) |
| `figures/rca_prince_stage_time_2026-11-15.pdf` | PRINCE, simulation only: transitions of each of the 35 stages in 1 ns bins, cell delays and interconnect delays |
| `results/prince_ops_l2_n1000.npz`, `prince_ops_l3_n1000.npz` | PRINCE, transitions per stage and 1 ns bin for 1000 traces, cell delays and interconnect delays |
| `results/rca_top_toggles_2026-11-15.txt` | Most active register bits, cells and nets |
| `results/*.log`, `results/stage_timing_lastround.json` | Printed numbers of each script |
| `scripts/` | Scripts that produce the above |

## Scripts

Run from `scripts/` with `python3 <script>`. Each takes about one minute.

| Script | Output |
|---|---|
| `stage_timing_lastround.py` | Assigns every net to an AES operation and times the transitions of trace 0. Imported by the others. |
| `plot_rca_sample_heatmap.py` | `rca_sample_heatmap` |
| `rca_top_and_heatmap.py` | `rca_top_toggles`, `rca_ops_heatmap` |
| `glitch_split_by_operation.py` | Functional and glitch counts with correlations (prints) |
| `plot_activity_map_lastround.py [first last]` | `activity_map_lastround`, optional sample range |
| `plot_model_vs_measured_map_lastround.py` | `model_vs_measured_map_lastround` |
| `prince_campaign_ops.py --run l2\|l3` | PRINCE: runs 1000 simulations (about 4 minutes on 14 cores) and writes `prince_ops_*_n1000.npz` |
| `prince_ops_analysis.py` | PRINCE: counts, glitches, timing and correlations per stage (prints) |
| `prince_round1_rca.py` | PRINCE: per-nibble CPA per round-1 stage, glitches per nibble, most active nets (`prince_round1_rca_2026-11-15.txt`) |
| `plot_prince_heatmaps.py` | PRINCE: `rca_prince_sample_heatmap`, `rca_prince_stage_time` |

## Inputs (read in place, not copied)

All under `/media/dillibabu/PortableSSD/code/MX_SE_SCA/`.

| Path | What |
|---|---|
| `fableak_measured_vs_model_2026-11-11/data/rounds/r*.npz` | 2000 simulated traces, transitions per net and clock cycle |
| `aes_naive_sca_L1L2L3_2026-07-27/netmap.json` | Net names, cell types, interconnect segments |
| `aes_naive_sca_L1L2L3_2026-07-27/sca/trace0_toggle_times_w11.json` | Toggle times of trace 0 in the ciphertext cycle |
| `cw305_aes_opensource_2026-07-22/aes/cw305_sdfrun_phys.v` | Netlist rebuilt from the FASM |
| `cw305_aes_opensource_2026-07-22/rtl/aes_core.v` | AES RTL |
| `silicon_aes_cw305_2026-09-23/openflow/openflow_cpa_5000.npz` | Measured CW305 traces |
| `prince_cw305_2026-07-30/build/` | PRINCE netlist, routed design, simulator binaries `cvcsim_l2` and `cvcsim_l3` |
| `prince_cw305_2026-07-30/sca/` | PRINCE net classes and CPA hypothesis |
