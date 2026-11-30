# AES TVLA/CPA contrast — 2026-10-10

Scope: stored first-placement AES full-cycle estimates at N=2159. The calculation uses the loaders, weights, hypotheses, and transition-bit groups from `combined_cpa_20261010.py`. Exact values, all 128 absolute t values, and all 16 correct-versus-best-incorrect candidate comparisons are in `tvla_cpa_contrast_20261010.json`. No new simulation or measurement was performed.

| Observation | Maximum absolute t | Mean absolute correct-key correlation | Rank-0 bytes |
|---|---:|---:|---:|
| Registers | 6.281491 | 0.250839 | 16 |
| Routing | 8.874078 | 0.120650 | 15 |
| Direct sum | 8.874078 | 0.120650 | 15 |

TVLA groups encryptions by a single true-key transition bit and tests a difference in group means. The reported number is the largest statistic across 128 tested bits. CPA correlates each byte's full HD hypothesis with the observation for each of 256 key candidates. Correct-key rank compares that correlation with incorrect-key correlations. Neither a maximum t value nor the mean correct-key correlation across bytes establishes every byte's rank.

## Local evidence

- Register maximum t is for zero-based byte 5, bit 2. Routing and direct-sum maximum t is for byte 14, bit 0.
- Routing's failed CPA unit is byte 7, not byte 14. Its correct candidate has absolute correlation 0.071974333; the best incorrect candidate has 0.080324505. Correct-key rank is 1.
- The direct sum has the same failed unit: correct correlation 0.071974371 and best incorrect correlation 0.080324503.
- Every register byte has positive correct-versus-best-incorrect correlation margin.
- Register activity equals 0.77 times the sum of sixteen true-key byte HD hypotheses. Maximum numerical discrepancy is 2.13e-14. Its mean correct-key correlation, 0.250839, is consistent with the 0.25 value for an ideal equal-variance independent sum of sixteen byte hypotheses; this ideal comparison is explanatory, not a proof of independence in the traces.
- The direct sum is numerically dominated by routing under the selected relative model weights. Standard deviation of the register estimate divided by that of routing is approximately 1.624e-7. This does not establish physical routing dominance. Individual correlation and t statistics are unchanged by a positive constant rescaling of an observation.

## Interpretation

The results are consistent. A large maximum t value can indicate a detectable dependence for one bit without making the correct candidate lead for every byte. Registers match the byte-HD attack more closely in this campaign; routing includes transition activity that does not follow exactly that HD model. The test does not identify which particular physical effect causes each correlation difference.

Recommended paper sentence:

> The register model recovers more AES bytes despite its smaller maximum TVLA value. TVLA tests bit-dependent differences in mean activity, while CPA ranks key candidates using byte activity predictions.

Recommended abstract edit: omit the numerical TVLA ranking and retain the key-recovery comparison. Explain this contrast beside the table in the results section, with the per-byte margins in the artifact.

Primary references: Schneider and Moradi, *Leakage Assessment Methodology*, https://eprint.iacr.org/2015/207; Brier, Clavier, and Olivier, *Optimal Statistical Power Analysis*, https://eprint.iacr.org/2003/152; Zhang et al., *Towards Sound and Optimal Leakage Detection Procedure*, https://eprint.iacr.org/2017/287.
