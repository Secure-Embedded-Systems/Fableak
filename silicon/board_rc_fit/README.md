# AES board response fit (2026-11-18)

Question: does a time-invariant board response h, applied to the simulated per-cycle AES estimates, explain the CW305 traces, and does h show a recharge lobe?

Run: `python3 rc_fit.py` (about 9 minutes). Output: `rc_fit.log`, `h_<spc>spc_<input>.npz`.

Method: fit h on 1000 traces, score on the other 1000. Three forms of h: free FIR (half a cycle before the edge to three cycles after), 1-pole RC (negative only), 2-pole RC. Inputs: L1, L3, L1+L3 per-cycle estimates from `fableak_measured_vs_model_2026-11-11/data/rounds`. Board traces from `silicon_aes_cw305_16spc_2026-11-17` at 16, 32 and 64 samples per cycle.

Results (input L1, held-out traces):

| samples per cycle | clock period | negative peak | sign change | positive peak | positive/negative area | peak abs r, estimate alone | peak abs r, FIR |
|---|---|---|---|---|---|---|---|
| 16 | 167 ns | 10 ns | 94 ns | 125 ns | 0.32 | 0.516 | 0.520 |
| 32 | 333 ns | 21 ns | 104 ns | 135 ns | 0.55 | 0.474 | 0.474 |
| 64 | 667 ns | 31 ns | 104 ns | 146 ns | 0.55 | 0.480 | 0.480 |

- h has a negative lobe and then a positive lobe. The sign changes about 100 ns after the edge at all three clock rates, so the lobe comes from the measurement path, not from the design.
- At 16 samples per cycle, the FIR explains more held-out variance than the negative-only RC (R2 0.101 against 0.076).
- The peak correlation does not rise. With one data-dependent cycle, the prediction at each sample is a scaled copy of the load-cycle estimate, so r cannot change.
- The fit cannot tell the board supply network from the AC-coupled scope input.
