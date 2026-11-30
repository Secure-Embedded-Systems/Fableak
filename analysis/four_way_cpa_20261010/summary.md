# Four-way CPA on stored traces

Known-key profiled combination; 200 disjoint training traces and 30 random partitions. Results below use 800 identical attack traces per method. Training cost is additional. Values are mean strict correct-key leads out of 16.

| Cipher / placement | Register | Routing | Combined (profiled) | Routing residual |
|---|---:|---:|---:|---:|
| AES placement1 | 16.00 | 9.27 | 15.97 | 0.23 |
| AES placement2 | 16.00 | 9.43 | 16.00 | 1.73 |
| PRINCE placement1 | 1.50 | 4.30 | 4.80 | 4.97 |
| PRINCE placement2 | 1.50 | 4.23 | 4.17 | 4.17 |

Combined coefficients use known correct-key HD labels on training traces. All attack ranks use held-out traces. Residual prediction uses the same training traces without key labels. The combined signal is a statistical projection, not calibrated whole-device power. No conclusion about physical leakage independence follows from these counts.

The JSON includes every split, coefficient, candidate rank, margin, and finite-grid disclosure trajectory. Repeated partitions overlap; their ranges describe sensitivity within these stored data. They do not establish generalization to other keys or independent campaigns.

Training and test encryptions use the same key. This is a same-key profiled diagnostic: knowing the training key also supplies the test key. It evaluates held-out candidate correlations, not a demonstrated attack on an unknown key. Transfer from a separate known profiling key to an unknown attack key has not been tested.
