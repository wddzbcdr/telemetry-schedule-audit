# Online Resource 1

Article: Evaluating telemetry schedules for microservice fault localization under matched sampling budgets
Target journal: Performance Evaluation
Contributor information is withheld for double-anonymized review.

## Review copy
Keep all six folders together and leave the eight internal ZIP files intact for scripts that read them. From the directory containing this README, run `shasum -a 256 -c SHA256SUMS.txt` on macOS or `sha256sum -c SHA256SUMS.txt` on Linux (347 entries). Check each internal manifest from its own directory after extracting the corresponding archive separately. For S23, enter the operator_audit_cli_v2 subdirectory first.

This copy removes identifying information, generalizes local path prefixes in diagnostic records and removes PDF creation dates. The S25 timestamp table has a normalized gzip header. Its review manifest also covers five historical run logs outside the original manifest. These changes and the corresponding package checksums do not alter data values, scripts, plans or original external source pins. Archive timestamps are packaging metadata. See LICENSE.txt for attribution and third-party terms.

| Folder | Contents |
|---|---|
| `A_Datasets_Pinning_Reproduction` | Pinned sources, raw-to-table code and recipes, acquisition-support and paired-rank tools, figure scripts, automated checks |
| `B_Phase_Endpoint_And_Opportunity_Controls` | Reference matrix, phase and endpoint controls, transport and live-collection measurements, boundary-marker sensitivity (S1-S16, S18, S21, S30, S31, S36, S43, S46) |
| `C_Mechanism_Case_Studies_And_Initialization` | Calibration, moment, guard, prehistory, card-fill and coordinate-shift controls (S22, S26, S37-S40, S42) |
| `D_Cross_Suite_And_Secondary_Probes` | RE1 transfer, metric-view control, EASE and GPU-inference probes, graph-method and BARO probes (S17, S19, S24, S27, S33, S44, S45, S47-S50) |
| `E_Supplementary_Analyses` | Reconstructed control scripts, added controls, reruns of the graph, EASE and BARO probes, the 90-case CIRCA run, a receiver-limited transport measurement, the Algorithm 1 decision rule, and the audit of Section 7.3 |
| `F_Paired_Comparisons` | Reanalysis of saved results, data behind Tables 3, 5b, 8 and 13–16 and Figure 6, supplementary Tables F1–F4, and a claim-to-file index |

## Crosswalk for the current manuscript
Start with `F_Paired_Comparisons/EVIDENCE_MAP.csv` for the revised analyses. Run `python F_Paired_Comparisons/rebuild.py` to check the numerical outputs (dependencies and methods in F/README.md). The results use the archived cases. No samples were added. The paired analysis used the archived A–E results. Review-copy changes are described above.
- MetricSifter is reference [44] in S26, [46] in the earlier Performance Evaluation draft and [47] here. The evaluation audit formerly numbered [59] is [9] here. The papers on update timing and queueing are now [41, 42].
- The older 141 checks refer to a previous text. Neither those checks nor a valid manifest authenticates the chronology of the local plan or validates every statement in this version. Only the archived Linux completion log is included. See Section 4 for its limitations.
- The former Table 8 appears as Table F1. Historical Tables 3, 5 and 13 are retained as F2, F3 and F4 respectively. The current Table 8 describes MetricSifter winners. Tables 5a and 5b use distinct controls. Tables 13a and 13b separate primary comparisons from single-phase descriptions.

## Guide to the submitted figures
Use this mapping for the current article. Folder names below are abbreviated to their initial letters in the table above. The figure numbers, file names and destination paths in older working notes refer to earlier layouts.
- Figure 1 — A/figure_generation/plot_figure1.py
- Figure 2 — E/code/plot_protocol.py
- Figure 3 — A/plot_sources/plot_preprocessing.py (the original output name begins with figure4)
- Figure 4 — A/plot_sources/plot_core_mechanism.py (see input preparation below)
- Figure 5 — E/code/plot_geometry_with_full.py
- Figure 6 — F/plot_phases.py, with F/results/phases.csv

The Section 5.4.5 results are in E/results/phase_calibration_summary.csv. For the additional audit, see E/results/audit_comparisons.csv, audit_sensitivity.csv and audit_http.csv. Historical relative paths and journal labels remain in the archived material. The target journal listed above is not a statement of acceptance or publication.

## Quick check
Run in a POSIX shell from the folder that holds this file. The last command needs numpy and pandas.
```
OR1="$PWD"
mkdir /tmp/or1_check && cd /tmp/or1_check
unzip -q "$OR1/A_Datasets_Pinning_Reproduction/primary_raw_to_table_source_and_recipes.zip"
python preflight.py --offline-only
python offline_verify.py
cd "$OR1"
python A_Datasets_Pinning_Reproduction/presubmission_checks/verify_manuscript_claims.py . /tmp/or1_check/report.csv
```

## Reading notes
- Files named PLAN, FROZEN or PRE_RUN are the original records of each analysis and are unchanged, so their checksums still match. Figure, table and reference numbers inside these records, and terms such as "v21" or "Table 5", refer to working drafts, not to the submitted article.
- Repeated masks, phases, horizons and scalers reuse the same incidents. They are not additional independent cases.
- Third-party raw traces and software wheels are not redistributed; the recipes give their public locations and checksums. Complete per-metric score checkpoints are not included.
- Campaign scripts are included for the primary RE2 cohorts, the calibration oracle, the graph-method, BARO and live-collection runs. The original scripts are not included for the common-eligibility analysis, S39, S40, S42, S43, S44 (RE1) and the probes in Table F1; derived tables or summaries of these are. Folder E has new code that reproduces the counts for these, except the Table F1 probes other than EASE.
- Common-eligibility decomposition in Section 5.2 (648 shared universes): S26 has the original summary. Case-level results from the new code are in folder E, `results/eligibility.csv.gz` (3,888 rows).
- For the RE3, FSE and AnoMod screens in Table F1, only the summary in F1 and in S26 is included.
- `primary_raw_to_table_source_and_recipes.zip` holds the repaired driver. It differs from the first archive (SHA-256 of the ZIP starts 65fca92ecd94) in `run_pipeline.py`, `preflight.py`, `README.md` and `MANIFEST_SHA256SUMS` only. Run `python run_pipeline.py --download-only`, then `python run_pipeline.py --run`.
- `presubmission_checks` was run on the version of 24 December 2026, with the printed numbers of that version in the script. Later changes are not in it. For example, the lower limit of the RE1 interaction is −12.00 there (resampled) and −11.73 in the article (exact enumeration, folder E, `re1_intervals.log`).
- Figure 4: panel values come from S22 (fixed post) and the S39 prehistory tables in folder C. The script names in folder A use older figure numbers. To redraw it, with DRAW as a new scratch folder and from this folder:

      mkdir -p DRAW/rca_calibration_oracle162_v1 DRAW/rca_warm_state162_v1
      cp C_Mechanism_Case_Studies_And_Initialization/S22_calibration_between_masks.csv DRAW/rca_calibration_oracle162_v1/between_masks.csv
      cp C_Mechanism_Case_Studies_And_Initialization/S39_paired_policy_summary.csv DRAW/rca_warm_state162_v1/paired_policy_summary.csv
      python A_Datasets_Pinning_Reproduction/plot_sources/plot_core_mechanism.py DRAW DRAW/Figure_4

  Figure 2 is drawn by `plot_protocol.py` in folder E. Figure 5 in the article is drawn by `plot_geometry_with_full.py` in folder E; the script in folder A draws the earlier version without full acquisition.
- Longer graph-method runs: folder E, `graph_300s.json` (pilot) and `circa_90.csv` (90 cases).
- MRR columns. In `S43_marker_sensitivity_summary.csv` and `S43_marker_small_offsets_summary.csv` (folder B) and `S44_summary.csv` (folder D), the legacy column `mrr` stores the sum of reciprocal ranks. Divide it by the row's `N` to obtain mean reciprocal rank, counting an absent root as zero. The files are unchanged. No MRR in the article is taken from these columns.
  - `within_common_mrr` and `all_common_mrr` in the same three files are also sums over `N` cases. They differ from `mrr` in the metrics that are ranked.
  - S43: `within_common` uses the metrics eligible under both initializations and all offsets of one policy. `all_common` uses those eligible under all policies, initializations and offsets of the file. Both apply per cohort, horizon and scope.
  - S44: `within_common` uses the metrics eligible under both initializations of one policy. `all_common` uses those eligible under all four policies and both initializations. Both apply per horizon and separately to held (`canonical`, `nozero`) and actual (`fixed_actual_*`) post-injection values. This scope is read from the eligible-metric counts in the file.
  - `mrr` in `S44_grand_common_summary.csv` already holds means. Do not divide it again.
- `LICENSE.txt` gives the terms for code, derived tables and third-party material.
- `SHA256SUMS.txt` lists every other file in the archive.
