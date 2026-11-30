# AES matched-trace-count TVLA

Reproduce from the workspace root:

```sh
python3 artifact/analysis/aes_matched_n_tvla_20261013/reproduce.py
```

`results.json` records the first 1000 AES placement-one encryptions, attack window 2570–2590 ns, eta=1, and 128 transition-bit partitions. It includes all signed Welch statistics, group sizes, selected maximum, input hashes, and the difference from the prior review record.

The cycle maximum is 6.3320398914367 for routing, rounded to 6.33 in the paper. Register and direct-sum maxima are also recorded. The binned 44.7 value comes from the existing root-cause report and was not recalculated here. All 1000 plaintext/ciphertext pairs were compared in order between the binned and cycle records and match.

This calculation uses stored transition counts. It runs no simulation, CPA attack, or hardware acquisition.
