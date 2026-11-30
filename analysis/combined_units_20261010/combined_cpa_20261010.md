# Four-way CPA on stored traces (2026-10-10)

Combined = sum of layer estimates; "model units" is the uncalibrated sum, "z-scored" gives each layer unit variance. PRINCE cell/routing/combined TVLA uses the sum over selected output nets of all 16 S-boxes. It does not observe every component in the cone or the whole-design routing set.

## AES_placement1_N2159

| Trace | Units at rank 0 | Mean rank | Mean correct-key absolute correlation | Maximum absolute t |
|---|---|---|---|---|
| register-only L1 | 16/16 | 0.0 | 0.251 | 6.28 |
| cell-only L2 | 5/16 | 34.88 | 0.049 | 6.11 |
| routing-only L3 | 15/16 | 0.06 | 0.121 | 8.87 |
| combined L1+L3, model units | 15/16 | 0.06 | 0.121 | 8.87 |
| combined L1+L3, z-scored | 16/16 | 0.0 | 0.216 | 7.84 |
| combined L1+L2+L3, model units | 15/16 | 0.06 | 0.121 | 8.87 |
| combined L1+L2+L3, z-scored | 16/16 | 0.0 | 0.186 | 8.01 |
| subtract L3|L1 (same-sample) | 1/16 | 58.88 | 0.036 | 7.52 |

variance_ratio_L3_to_raw_sum = 0.9999998436819224; r_L1_L3 = 0.481

## PRINCE_placement1_N1000

| Trace | Units at rank 0 | Mean rank | Mean correct-key absolute correlation | Maximum absolute t |
|---|---|---|---|---|
| register-only L1 (whole design) | 1/16 | 7.56 | 0.094 | 7.87 |
| cell-only L2 (cone) | 16/16 | 0.0 | 1.0 | 5.83 |
| routing-only L3 (cone) | 4/16 | 5.38 | 0.465 | 7.32 |
| combined L1+L3, model units | 4/16 | 5.38 | 0.465 | 7.31 |
| combined L1+L3, z-scored | 4/16 | 5.94 | 0.336 | 8.62 |
| combined L1+L2+L3, model units | 4/16 | 5.38 | 0.465 | 7.31 |
| combined L1+L2+L3, z-scored | 15/16 | 0.06 | 0.71 | 9.32 |
| combined L2+L3, z-scored | 16/16 | 0.0 | 0.85 | 6.97 |
| subtract L3|L1 (same-sample) | 6/16 | 5.31 | 0.463 | 7.83 |

variance_ratio_L3_to_raw_sum_nibble0 = 0.9994026503587314

## PRINCE_placement2_N1000

| Trace | Units at rank 0 | Mean rank | Mean correct-key absolute correlation | Maximum absolute t |
|---|---|---|---|---|
| register-only L1 (whole design) | 1/16 | 7.56 | 0.094 | 7.87 |
| cell-only L2 (cone) | 16/16 | 0.0 | 1.0 | 5.83 |
| routing-only L3 (cone) | 4/16 | 6.19 | 0.444 | 8.56 |
| combined L1+L3, model units | 4/16 | 6.19 | 0.444 | 8.55 |
| combined L1+L3, z-scored | 5/16 | 5.88 | 0.35 | 8.37 |
| combined L1+L2+L3, model units | 4/16 | 6.19 | 0.444 | 8.55 |
| combined L1+L2+L3, z-scored | 12/16 | 0.44 | 0.647 | 9.16 |
| combined L2+L3, z-scored | 15/16 | 0.06 | 0.797 | 6.94 |
| subtract L3|L1 (same-sample) | 4/16 | 6.31 | 0.436 | 8.74 |

variance_ratio_L3_to_raw_sum_nibble0 = 0.999579702288749
