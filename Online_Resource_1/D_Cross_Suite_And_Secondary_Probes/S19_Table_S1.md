# Supplementary Table S1 — Accelerator-backed LLM inference transfer

Correct target pod AC1 out of 120 (MRR in parentheses). No independent physical root or online detection claim. Data exact source and author function snapshot described in S19 predeclared plan.

| Scoring window / scaler / representation | Full | RR4 | Burst4 phase1 | Burst4 phase2 | RR16 | Burst16 phase1 | Burst16 phase8 |
|:--|--:|--:|--:|--:|--:|--:|--:|
| full / nsigma / canonical | 84 (0.805) | 86 (0.808) | 68 (0.714) | 68 (0.717) | 0 (0.000) | 13 (0.200) | 16 (0.224) |
| full / nsigma / carry_nozero | 84 (0.803) | 85 (0.801) | 76 (0.755) | 76 (0.754) | 0 (0.000) | 28 (0.275) | 31 (0.293) |
| full / nsigma / observed_only | 85 (0.805) | 82 (0.789) | 71 (0.729) | 73 (0.731) | 0 (0.000) * | 0 (0.000) * | 0 (0.000) * |
| full / baro / canonical | 43 (0.640) | 54 (0.675) | 28 (0.549) | 28 (0.542) | 0 (0.000) | 16 (0.212) | 3 (0.142) |
| full / baro / carry_nozero | 43 (0.640) | 55 (0.681) | 31 (0.565) | 32 (0.560) | 0 (0.000) | 30 (0.287) | 33 (0.299) |
| full / baro / observed_only | 44 (0.646) | 61 (0.710) | 33 (0.570) | 36 (0.586) | 0 (0.000) * | 0 (0.000) * | 0 (0.000) * |
| prefix60 / nsigma / canonical | 84 (0.803) | 72 (0.737) | 68 (0.714) | 68 (0.717) | 0 (0.000) | 13 (0.200) | 1 (0.015) |
| prefix60 / nsigma / carry_nozero | 84 (0.801) | 80 (0.773) | 76 (0.755) | 76 (0.754) | 0 (0.000) | 28 (0.275) | 3 (0.025) |
| prefix60 / nsigma / observed_only | 85 (0.802) | 75 (0.751) | 71 (0.729) | 73 (0.731) | 0 (0.000) * | 0 (0.000) * | 0 (0.000) * |
| prefix60 / baro / canonical | 46 (0.652) | 35 (0.584) | 28 (0.549) | 28 (0.542) | 0 (0.000) | 16 (0.212) | 0 (0.008) |
| prefix60 / baro / carry_nozero | 46 (0.650) | 36 (0.588) | 31 (0.565) | 32 (0.560) | 0 (0.000) | 30 (0.287) | 3 (0.025) |
| prefix60 / baro / observed_only | 45 (0.648) | 38 (0.601) | 33 (0.570) | 36 (0.583) | 0 (0.000) * | 0 (0.000) * | 0 (0.000) * |

* All cases empty (explicit numerical abstention, not a wrong causal conclusion). Exact absent-root/empty and failed counts, per-fault strata, finite count and paired gains/losses are in S19 CSVs.
