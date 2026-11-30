# Root-cause analysis of the AES-P1 leakage, 2026-11-15

Design: round-based AES-128 on the CW305 (Artix-7 xc7a35t), open-source flow, placement AES-P1.
Data: 2000 simulated traces (per-net transition counts for 12 clock cycles, cell-delay run and interconnect-delay run) and 2000 measured CW305 traces for the same plaintexts (4 samples per 20 ns clock cycle).

## 1. Result in one paragraph

Only section 3 uses the FPGA measurement. Sections 4 to 7 are simulation.

The key information in the L2 and L3 models sits in the glitches of the SubBytes logic.
Functional transitions carry almost none.
With interconnect delays, the SubBytes nets glitch three times as often as with cell delays (792 against 244 per trace), and the correlation of those glitches with the state-register Hamming distance rises from 0.22 to 0.54.
MixColumns and AddRoundKey switch as much or more, but their glitches correlate weakly and act mostly as noise.
The key schedule is constant because the key is fixed.
This explains why L3 recovers 15 key bytes and L2 recovers 5 at N = 2159.

## 2. What each clock cycle does

From `aes_core.v`: each clock edge loads the result of the previous round into the state register, and the logic then computes the next round.

| Model cycle | Measured samples | Register | Logic |
|---|---|---|---|
| 9 | 41 to 44 | loads the round 8 result | computes round 9 |
| 10 | 45 to 48 | loads the round 9 result | computes round 10 (final round) |
| 11 | 49 to 52 | state and output registers load the ciphertext | re-evaluates on the ciphertext, result unused |
| 12 | 53 to 56 | idle (`busy_o` low) | idle |

The cycle assessed in the paper is model cycle 11, the ciphertext-load cycle.
The L1 hypothesis is the Hamming distance between the round 9 result and the ciphertext.
The glitches in that cycle come from logic that re-evaluates on the ciphertext, not from the final-round computation.

The synthesis tool renamed the state register to `aes_core.sbb_i`.

## 3. Measured against simulated (figure `model_vs_measured_map_lastround_2026-11-15.pdf`)

Correlation of the per-cycle estimates with every measured sample, N = 2000, threshold 4.5/sqrt(N) = 0.101.

| Sample | 48 | 49 | 50 | 51 | 52 | 53 | 54 | 55 | 56 |
|---|---|---|---|---|---|---|---|---|---|
| L1 | 0.02 | -0.34 | -0.53 | -0.45 | -0.16 | 0.28 | 0.37 | 0.36 | 0.19 |
| L2 | -0.00 | -0.17 | -0.28 | -0.23 | -0.06 | 0.17 | 0.23 | 0.21 | 0.14 |
| L3 | 0.00 | -0.24 | -0.40 | -0.34 | -0.09 | 0.22 | 0.31 | 0.29 | 0.18 |

- Each model cycle correlates with a group of eight samples, four negative followed by four positive, shifted by four samples per round.
- The three estimates show the same pattern at different amplitudes. The measurement does not separate the layers.
- The strongest cell overall is L1 in cycle 9 (-0.56), slightly above the ciphertext cycle (-0.53).
- In simulation the circuit is active for at most two samples per cycle (section 4). The second half of the measured response is the board, not the circuit.

## 4. Simulated timing inside a cycle

Latest transition after the clock edge, over 1000 traces (100 ps bins, `timed_naive1000/stack.npz`) and trace 0 per net:

| Delay set | Latest transition |
|---|---|
| Cell delays only | 1.1 ns |
| Interconnect delays | 9.4 ns (9.1 ns in trace 0) |

The clock period is 20 ns, so the simulated slack is about 10.6 ns.
Samples 3 and 4 of every cycle contain no transitions.

Trace 0, ciphertext cycle, interconnect delays, per operation:

| Operation | Nets active | Transitions | First (ps) | Median (ps) | Last (ps) |
|---|---|---|---|---|---|
| SubBytes | 677 | 1242 | 150 | 2085 | 4974 |
| MixColumns | 197 | 494 | 744 | 3489 | 6521 |
| AddRoundKey | 259 | 552 | 0 | 3430 | 8455 |
| Key schedule | 506 | 872 | 150 | 2608 | 9075 |

## 5. Simulated average activity per sample (figure `rca_sample_heatmap_2026-11-15.pdf`)

This figure is simulation only. No measured data enters it.
The simulated transitions of each 20 ns clock cycle are binned into 4 samples of 5 ns, the same rate as the CW305 capture, so that the two can be compared.
The column names S45 to S52 below use the numbering of the measured trace (section 3). The figure labels them 1 to 4 within each cycle.

Mean count per trace, N = 2000. L1 rows count register bits that toggle. L2 and L3 rows count transitions, unweighted. The last column is the correlation of the row with the state-register Hamming distance in the ciphertext cycle.

| Layer | Row | S45 | S46 | S49 | S50 | r with HD |
|---|---|---|---|---|---|---|
| L1 | State register | 64 | 0 | 64 | 0 | (is the HD) |
| L1 | Output register | 16 | 0 | 67 | 0 | 0.00 |
| L1 | Key register | 134 | 0 | 124 | 0 | constant |
| L2 | SubBytes | 685 | 0 | 686 | 0 | 0.22 |
| L2 | MixColumns | 262 | 0 | 298 | 0 | 0.07 |
| L2 | AddRoundKey | 527 | 0 | 416 | 0 | 0.08 |
| L2 | Key schedule | 853 | 0 | 772 | 0 | constant |
| L3 | SubBytes | 1233 | 0 | 1234 | 0 | 0.53 |
| L3 | MixColumns | 324 | 45 | 458 | 63 | 0.15 |
| L3 | AddRoundKey | 457 | 91 | 443 | 89 | 0.10 |
| L3 | Key schedule | 890 | 205 | 706 | 162 | constant |

Samples 47, 48, 51 and 52 are zero in every row.
MixColumns logic switches in cycle 10 although the final round has no MixColumns: the logic is always evaluated and a multiplexer discards the result.

## 6. Simulated functional transitions against glitches (figure `rca_ops_heatmap_2026-11-15.pdf`)

Ciphertext cycle, N = 2000. A functional transition is a net that ends the cycle at a different value (odd number of toggles). Glitches are all remaining transitions.

| Operation | Delays | Functional (mean) | r with HD | Glitches (mean) | r with HD |
|---|---|---|---|---|---|
| SubBytes | cell | 442 | 0.06 | 244 | 0.22 |
| SubBytes | interconnect | 442 | 0.06 | 792 | 0.54 |
| MixColumns | cell | 107 | 0.03 | 191 | 0.06 |
| MixColumns | interconnect | 107 | 0.03 | 414 | 0.14 |
| AddRoundKey | cell | 103 | -0.01 | 313 | 0.07 |
| AddRoundKey | interconnect | 103 | -0.01 | 429 | 0.09 |
| Key schedule | cell | 342 | constant | 430 | constant |
| Key schedule | interconnect | 342 | constant | 526 | constant |

All four operations together: functional 0.06, glitches 0.20 (cell delays) and 0.48 (interconnect delays).
The value 0.48 agrees with the correlation of 0.495 between the weighted L1 and L3 traces found earlier.

Likely mechanism, not tested directly: the state register feeds the S-box LUTs. With cell delays only, all inputs of a first-level LUT arrive together and that LUT cannot glitch. With interconnect delays the inputs arrive 0.5 to 1.5 ns apart, so the number of glitches grows with the number of input bits that change, which is the Hamming distance.

## 7. Most active elements in simulation (`results/rca_top_toggles_2026-11-15.txt`)

- **L1.** All 128 state-register bits toggle with probability 0.44 to 0.57. Highest: `aes_core.sbb_i[88]` (SLICE_X46Y93_A5Q, FDRE, 0.571), `sbb_i[24]` (0.558), `sbb_i[56]` (0.557).
- **L2.** Busiest cells outside the key schedule drive the next-state signals: `aes_core.state_new[114]` (SLICE_X47Y85_AO6, LUT6_2, 3.10 transitions), `state_new[58]` (3.07), `state_new[26]` (3.02). Their correlation with the HD is near zero.
- **L3.** Busiest nets are MixColumns nets: SLICE_X35Y76_BO6 (6.37 transitions, 1.48 with cell delays), SLICE_X32Y74_AO6 (5.61), SLICE_X34Y76_BO6 (5.47). Their correlation with the HD is near zero.
- **Nets that correlate most with the HD** are SubBytes nets with 1 to 2 transitions: SLICE_X43Y94_BO6 (r = 0.20), SLICE_X43Y94_BO5 (0.19), SLICE_X32Y71_CO5 (0.18). With cell delays the best net reaches 0.10.

The busiest elements are not the ones that leak.

## 8. Method

- **Operation of a net.** Every net is traced back through the rebuilt netlist (`cw305_sdfrun_phys.v`) to the registers that feed it. One state byte only: SubBytes. Several state bytes: MixColumns (ShiftRows is wiring). State and key registers: AddRoundKey. Key registers only: key schedule.
- **Counts.** Per-cycle transition counts of every net from the 2000 simulations (`data/rounds/r*.npz`, T2 = cell delays, T3 = interconnect delays).
- **Split into samples.** The share of a cycle that falls in each 5 ns sample comes from the toggle times of trace 0 in the ciphertext cycle and is applied to every cycle.
- **Sample alignment.** Model cycle c is matched to measured samples 4c+5 to 4c+8, from the correlation map.

## 9. Limits

- The operation labels are approximate. A LUT6_2 has two outputs that share inputs, so a net can be assigned to AddRoundKey when the shared LUT also holds key-schedule logic.
- The correlation target is the summed Hamming distance of all 16 state bytes, not a per-byte CPA.
- Counts are unweighted. The L3 model in the paper weights each net by its segments and switch points.
- The sample split rests on one trace.
- The sample alignment is inferred from the correlation, not from the trigger offset of the capture.
- About 24% of the interconnect arcs have no delay and are simulated as zero.
- The slack is read from simulated switching times, not from a static timing analysis.

## 10. Points for the paper

- "We assess the clock cycle of the final round" can be read as the cycle that computes round 10. The assessed cycle is the one that loads the ciphertext.
- The figure `rca_sample_heatmap_2026-11-15.pdf` is single-column size (3.45 in by 2.45 in) and fits Section IV next to "The glitches carry the key in both models". The paper is at 4 pages, so another figure has to give way.
- A per-byte CPA restricted to the SubBytes nets would confirm the result directly. Not done yet.

# PRINCE-P1

Design: fully unrolled PRINCE, one 84 ns clock cycle per encryption, placement PRINCE-P1.
Everything in this part is simulation. No FPGA measurement of PRINCE is used.
Data: 1000 new simulations per delay set (`scripts/prince_campaign_ops.py`), same plaintexts as the paper's N = 1000 campaign. The round-1 S-box transition counts are identical to the stored campaign, trace by trace.

## P1. Result in one paragraph

The round-1 S-box outputs are 64 nets with 32 functional transitions per trace, and these transitions are the CPA hypothesis.
With cell delays these nets do not glitch, so their transition count equals the hypothesis (r = 1.00). This is why L2 is a control.
With interconnect delays the same nets carry 35 additional glitches per trace that do not follow the hypothesis (r = -0.13), and the correlation of the total drops to 0.44. This is why L3 recovers 4 of 16 nibbles on these nets.
Every later stage adds glitches that are unrelated to the hypothesis, about 14 900 transitions per trace against 67 on the S-box nets. This is why the interconnect model over all nets recovers nothing.

## P2. Operation of each net

The PRINCE core is built from named LUT instances, so every net has an exact stage: `IW` (input whitening), `LS`/`LM`/`LA` 0 to 4 (S-box, M-layer, key addition of rounds 1 to 5), `MS`/`MM`/`MI` (middle rounds 6 and 7), `RA`/`RM`/`RS` 0 to 4 (rounds 8 to 12), `FW` (output whitening).
2240 of the 2305 core LUT outputs are mapped. Each stage has 64 nets.

## P3. Simulated activity per sample (figure `rca_prince_sample_heatmap_2026-11-15.pdf`)

The 84 ns clock cycle is binned into 4 samples of 21 ns. Mean count per trace, N = 1000. The last column is the correlation of the row total with the CPA hypothesis (predicted transitions of the 64 round-1 S-box outputs, correct key).

| Layer | Row | S1 | S2 | S3 | S4 | r with hypothesis |
|---|---|---|---|---|---|---|
| L1 | Registers | 71 | 2 | 4 | 1 | -0.03 |
| L2 | Whitening in | 32 | 0 | 0 | 0 | 0.76 |
| L2 | S-box, round 1 | 32 | 0 | 0 | 0 | 1.00 |
| L2 | M-layer and key, round 1 | 96 | 0 | 0 | 0 | -0.02 |
| L2 | Rounds 2 to 5 | 1512 | 0 | 0 | 0 | 0.03 |
| L2 | Rounds 6 and 7 | 635 | 0 | 0 | 0 | 0.03 |
| L2 | Rounds 8 to 12 | 5463 | 0 | 0 | 0 | 0.02 |
| L2 | Whitening out | 461 | 0 | 0 | 0 | 0.04 |
| L2 | Logic outside PRINCE | 9601 | 1 | 9 | 1 | 0.08 |
| L3 | Whitening in | 53 | 0 | 0 | 0 | 0.24 |
| L3 | S-box, round 1 | 67 | 0 | 0 | 0 | 0.44 |
| L3 | M-layer and key, round 1 | 183 | 0 | 0 | 0 | 0.38 |
| L3 | Rounds 2 to 5 | 2670 | 0 | 0 | 0 | -0.05 |
| L3 | Rounds 6 and 7 | 1397 | 0 | 0 | 0 | -0.02 |
| L3 | Rounds 8 to 12 | 9609 | 1206 | 0 | 0 | -0.05 |
| L3 | Whitening out | 392 | 144 | 0 | 0 | -0.03 |
| L3 | Logic outside PRINCE | 8969 | 891 | 9 | 1 | -0.04 |

At 4 samples per cycle almost everything falls in the first sample. The stage-against-time figure (P5) resolves what happens inside it.

## P4. Functional transitions against glitches

| Stage | Delays | Functional | r | Glitches | r |
|---|---|---|---|---|---|
| Whitening in | cell | 32.0 | 0.76 | 0.0 | none |
| Whitening in | interconnect | 32.0 | 0.76 | 21.0 | -0.45 |
| S-box, round 1 | cell | 31.9 | 1.00 | 0.0 | none |
| S-box, round 1 | interconnect | 31.9 | 1.00 | 34.8 | -0.13 |
| M-layer and key, round 1 | cell | 63.7 | 0.01 | 32.0 | -0.03 |
| M-layer and key, round 1 | interconnect | 63.7 | 0.01 | 119.1 | 0.36 |
| Rounds 2 to 5 | cell | 384 | -0.03 | 1128 | 0.03 |
| Rounds 2 to 5 | interconnect | 384 | -0.03 | 2286 | -0.04 |
| Rounds 6 and 7 | cell | 96 | -0.04 | 539 | 0.04 |
| Rounds 6 and 7 | interconnect | 96 | -0.04 | 1301 | -0.02 |
| Rounds 8 to 12 | cell | 479 | 0.00 | 4984 | 0.02 |
| Rounds 8 to 12 | interconnect | 479 | 0.00 | 10336 | -0.05 |

- Every stage has about 32 functional transitions per trace (half of its 64 nets).
- The glitches grow with depth: none at the input, about 1150 per stage at the output with interconnect delays, about 420 with cell delays.
- In PRINCE the glitches hide the key. In AES they carry it. The difference is the hypothesis: in AES it is the register Hamming distance, which sets how many S-box inputs change and therefore how many glitches follow. In PRINCE it is the functional transition of the S-box output itself, and glitches on that net only add counts that do not follow it.
- The round-1 M-layer glitches correlate with the hypothesis (0.36): the number of glitches there follows the number of S-box outputs that change.
- The input whitening correlates at 0.76 because its transitions are the S-box input bits.

## P5. Timing (figure `rca_prince_stage_time_2026-11-15.pdf`)

| Delay set | Latest transition in the core |
|---|---|
| Cell delays | 6 ns |
| Interconnect delays | 32 ns |

The clock period is 84 ns, so the simulated slack is about 52 ns.
The figure shows each of the 35 stages against time in 1 ns bins. With interconnect delays the activity front moves from the input to the output at about 1 ns per stage, and every stage keeps switching until the front has passed.

## P6. Logic outside the PRINCE core

About 9600 transitions per trace come from logic nets that are not PRINCE cells, more than the whole core with cell delays (8200).
They do not correlate with the hypothesis and are almost the same for both delay sets.
The registers show activity at 0, 4, 24, 44 and 64 ns, so part of this logic runs on another clock.
These nets are in the all-net L2 and L3 traces and add to the noise there. I have not identified them further.

## P7. Limits

- The correlation is with the summed hypothesis of all 16 nibbles, not a per-nibble CPA.
- Counts are unweighted.
- 65 core LUT outputs are not mapped to a stage and are counted under logic outside PRINCE.
- 28.5% of the interconnect arcs have no delay and are simulated as zero.
- One fixed key, and every encryption starts from the reset state.

## P8. Which nibbles leak, and from which round-1 nets (`results/prince_round1_rca_2026-11-15.txt`)

Per-nibble CPA with the paper's hypothesis (predicted transitions of the 4 round-1 S-box outputs of the nibble), N = 1000, simulation. A nibble is recovered when no other guess has a higher absolute correlation.

| Observed nets | Cell delays | Interconnect delays | Nibbles (interconnect) |
|---|---|---|---|
| S-box round 1, the 4 nets of the nibble | 16 | 4 | 0, 2, 9, 12 |
| Whitening in, the 4 nets of the nibble | 8 | 0 | |
| S-box round 1, all 64 nets | 16 | 2 | 3, 12 |
| M-layer round 1, all 64 nets | 1 | 7 | 0, 1, 3, 7, 8, 9, 12 |
| Key addition round 1, all 64 nets | 1 | 2 | 1, 7 |
| Round 1, all 256 nets | 15 | 7 | 0, 1, 2, 3, 7, 8, 12 |
| S-box round 2, all 64 nets | 0 | 3 | 1, 7, 8 |
| All 2240 core nets | 1 | 1 | 13 |

The first row reproduces the paper: 16 of 16 as a control with cell delays, 4 of 16 with interconnect delays.

Per nibble on the 4 S-box nets, interconnect delays:

| Nibble | Rank | r, correct key | Glitches per trace | Recovered |
|---|---|---|---|---|
| 9 | 0 | 0.78 | 0.35 | yes |
| 0 | 0 | 0.76 | 0.50 | yes |
| 12 | 0 | 0.79 | 1.20 | yes |
| 2 | 0 | 0.59 | 1.40 | yes |
| 4 | 1 | 0.79 | 0.98 | |
| 3 | 1 | 0.75 | 1.48 | |
| 14 | 1 | 0.48 | 3.28 | |
| 6 | 2 | 0.73 | 0.72 | |
| 7 | 3 | 0.65 | 2.56 | |
| 1 | 6 | 0.50 | 2.12 | |
| 5 | 9 | 0.34 | 1.67 | |
| 13 | 9 | 0.16 | 4.20 | |
| 8 | 13 | 0.07 | 2.92 | |
| 10 | 13 | 0.05 | 2.59 | |
| 15 | 13 | -0.01 | 5.58 | |
| 11 | 15 | 0.01 | 3.27 | |

- Every nibble has 2.0 functional transitions per trace. Only the glitches differ.
- Recovered nibbles have 0.86 glitches per trace on average, the others 2.61.
- Over the 16 nibbles, the correlation between the r of the correct key and the mean number of glitches is -0.82. The fewer glitches the placement gives a nibble, the better the nibble is recovered.
- Nibbles 3, 4 and 14 are at rank 1 and nibble 6 at rank 2. These are the candidates for the additional nibbles disclosed with more traces.
- The round-1 M-layer recovers 7 nibbles with interconnect delays and 1 with cell delays. There the glitches carry the key, as in AES: the number of M-layer glitches follows the number of S-box outputs that change.
- Chance level is 1 nibble. Four or more occur with probability 0.015.

Most active round-1 nets, interconnect delays (mean transitions per trace, in brackets with cell delays):

| Stage | Signal | Net (site and output pin) | Transitions | r with nibble hypothesis |
|---|---|---|---|---|
| S-box | `LS0_60` | SLICE_X50Y71_DO5 | 2.52 (0.53) | 0.29 |
| S-box | `LS0_31` | SLICE_X53Y76_AO6 | 2.25 (0.50) | 0.47 |
| S-box | `LS0_52` | SLICE_X49Y76_AO5 | 2.13 (0.49) | 0.15 |
| S-box | `LS0_47` | SLICE_X50Y83_AO5 | 2.02 (0.51) | -0.15 |
| M-layer | `LM0_20` | SLICE_X46Y74_DO6 | 3.32 (0.49) | -0.03 |
| M-layer | `LM0_60` | SLICE_X42Y74_CO5 | 2.35 (0.53) | 0.04 |
| M-layer | `LM0_8` | SLICE_X43Y74_AO6 | 2.31 (0.52) | -0.02 |
| Key addition | `LA0_9` | SLICE_X47Y76_CO6 | 3.05 (1.50) | 0.06 |
| Key addition | `LA0_18` | SLICE_X50Y83_DO5 | 2.97 (1.50) | 0.01 |
| Key addition | `LA0_60` | SLICE_X42Y75_AO6 | 2.56 (1.52) | 0.04 |

`LS0_60`, `LS0_61` and `LS0_62` belong to nibble 15, the nibble with the most glitches and no recovery.
The busiest nets of the whole core are in the last round: `RS4_12` (29.2 transitions per trace, 8.6 with cell delays), `RM4_17` (28.5), `RM4_15` (28.1).

Not done: the input arrival times of each S-box LUT from the SDF, which would tie the glitch count of a nibble to the interconnect delays of its four input paths.
