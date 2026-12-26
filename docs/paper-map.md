# From the manuscript to the evidence

Use [files.csv](files.csv) for exact paths and [the archived evidence map](../Online_Resource_1/F_Paired_Comparisons/EVIDENCE_MAP.csv) for the selection rules. A–F denote directories under `Online_Resource_1`. Short F output names below refer to [F/results](../Online_Resource_1/F_Paired_Comparisons/results/). Check the current manuscript numbering here before relying on old plans.

| Manuscript | Where to look | What to check |
| --- | --- | --- |
| Tables 1, 2a and 2b | Manuscript, cited literature and definitions | Context and notation. The code does not verify the literature review. |
| Section 4 | A050, E071, [primary](../primary/) | Archived Linux log and seven stages. No separate Debian log. |
| Table 3 | B013, F010 budget.csv | Original 721 s and trimmed 720 s give 75/83. Original 60 s and trimmed 48 s give 84/86 and 81/82. |
| Table 4 and Fig. 3 | F015 eligibility.csv, A/plot_sources, A033 | Use the own-eligibility counts. The full-window pairs are 75/83, 78/79 and 77/78. |
| Table 5a and Fig. 4A | C003 and first four rows of F004 | Four-mask intersection at reference offsets. Hit differences are −15, 0 and +1. |
| Abstract and Table 5b | E066 and F011 calibration.csv | Select matched and oracle. RE2 shift +3.55 points, or +1.50 excluding TrainTicket. The 375-case RE1 shift is +4.63. The dense fit uses additional information. |
| Table 6 and Fig. 4B | C034, E/code/controls.py | Compare cold and warm on the same windows. The 72-case balanced vs sorted comparison goes from 68/54 to 64/65. The plot uses the all-common selection. |
| Table 7 | E064 metricsifter_table7.csv | Boundary 160, small view, N-sigma. Sock Shop burst phases 1 and 2 give 12 and 11 hits with zeros, 5 and 14 without. |
| Table 8 | D/S49_catalog_mechanism_summary.json, F017 metric_winners.csv | Group leading metric prefixes under full acquisition. A leading node metric need not identify the target. |
| Table 9 and Fig. 5 | D067–D068, E/results/input_geometry.csv, F014 circa.csv | At 300 s CIRCA returned 36, 1 and 35 rankings for RR, burst and full acquisition, respectively. These are completion counts. |
| Tables 10 and 12 | Manuscript discussion and Algorithm 1 | Interpretive guidance, with synthetic decision tests in E. |
| Table 11 | B003, B028, B048–B049, B054, E/results/transport_summary.csv | Separate the archived live runs, replay and transport measurements. No new live measurements were made here. |
| Tables 13a and 13b, Fig. 6 | E040, F016, F018 and F019 | Compare service offsets with synchronized collection. The four complete-delivery intervals fall inside ±5 points. Individual rotations can fall outside. |
| Tables 14 and 15 | F012, F021–F022 | A capacity of 64 leaves joint coverage at 73.3% on RE2 and 83.3% on SocialNetwork. For RE2 with initial zeros, the net loss is 183 + 0 − 10 = 173 across 1,440 pairs. |
| Table 16 | E043 and F023 transport.csv | Rotation 1, summed application bytes. Increases are 9.87% and 14.07%. |
| Tables F1–F4 | F002–F005 and [guide](../evidence/README.md) | Historical exports retained separately from the regenerated comparisons. |

The [original figure guide](../Online_Resource_1/README.md) names the six scripts. The [mixture illustration](../evidence/SFig_mixture_audit.png) uses C019, including 59,932 + 6,275 + 1,515 = 67,722 records. The [RE1 comparison](../evidence/S44_re1_effect.png) uses D030 and D036. These two supplement figures do not replace manuscript Figures 1 and 4.

## Interpreting older labels

The preprocessing image starts with `figure4` and appears as Figure 3 in this draft. Earlier Table 8 (secondary probes) became F1. The reference in E to the EASE adapter belongs with F1. F's reference to Section 3.4 predates the current unnumbered AI declaration. Historic journal labels and paths remain in some nested records. The historical 141-claim check covers a prior draft. This map uses the comparison manuscript supplied for this packaging pass.
