# Appendix E. Supplementary analyses (25 and 26 December 2026)

Code and runs by Claude Opus 5.6 (Anthropic), an AI tool, at the author's request. These are automated analyses of public traces.
Except for `audit_*`, they reuse the traces of the main analysis. None is an independent human replication.
`PLAN.md` was fixed before its outputs were computed and `PLAN_ADDENDUM.md` before parts B4 and B5 (`results/PLAN.sha256`).
`PLAN_RERUNS.md` covers the reruns and new measurements below; its versions are hashed in `results/PLAN_RERUNS.sha256`.
The published results were known at all of these times, so all analyses are post hoc, with one exception: `PLAN_AUDIT.md` was hashed with its code
before any sampled schedule was scored on its cases (`results/PLAN_AUDIT.sha256`). It states what was already known.

| Manuscript section | Code | Result |
|---|---|---|
| 3.3, 5.2, 5.3, 5.4.1 interaction intervals | `exact_intervals.py` | `exact_intervals.log` |
| 5.2 common eligibility | `controls.py eligibility` | `eligibility.csv.gz` |
| 5.4.2 prehistory | `controls.py prehistory` | `prehistory.csv.gz` |
| 5.4.3 backfill | `controls.py backfill` | `backfill.csv.gz` |
| 5.4.4 numerical origin | `controls.py origin` | `origin.csv.gz` |
| 5.4.5 phases, mean or scale, lower rows of Table 5 | `phase_calibration.py`, `phase_summary.py` | `phase_calibration*.csv*` |
| 5.4.5 floors and target offsets | `floor_and_target.py`, `floor_target_summary.py` | `floor_and_target*.csv*` |
| 6.1 RE1 | `controls.py re1`, `re1_intervals.py` | `re1.csv.gz`, `re1_intervals.log` |
| 6.1 MetricSifter, Table 7 | `independent_table7_from_raw.py` in folder A | `metricsifter_table7.csv` |
| 6.2 full-acquisition control, Figure 5 | `input_geometry.py`, `plot_geometry_with_full.py` | `input_geometry.csv` |
| 7.3 audit with rules fixed before scoring, Table 13 | `audit_cases.py`, `audit_http.py`, `audit_decide.py` | `audit_*` |
| 7.3 full acquisition, single phases, loss, service-level clusters (added after the results) | `audit_sensitivity.py` | `audit_sensitivity.csv` |
| 7.3 Eadro full acquisition before and after trimming, case-level ranks | `eadro_trim_check.py` | `eadro_trim_check.csv` |
| Figure 2 | `plot_protocol.py` | figure only |
| 7.4 marker offsets | `controls.py marker` | `marker.csv.gz` |
| 4 repaired RE2 driver, full run | folder A, `run_pipeline.py` | `repaired_driver.log` |
| 6.2 graph methods, 15 s repeat | folder D scripts, unchanged | `lingam_repeat_15s.json`, `circa_repeat_15s.json` |
| 6.2 graph methods, 300 s cap | `graph_long_cap.py` | `graph_300s.json` |
| 6.2 CIRCA on 90 cases, Table 9 | `circa_90.py` | `circa_90.csv` |
| 6.3 BARO probe, repeat | folder D script, unchanged | `baro_end_to_end.json` |
| 7.1 receiver-limited transport | `transport_f5.py`, `transport_summary.py` | `transport.csv`, `transport_summary.csv` |
| 7.2 Algorithm 1, steps 4 and 5 | `decision_rule.py`, `test_decision_rule.py` | synthetic tests; applied in Section 7.3 |
| Table 8, EASE adapter | `ease_adapter.py` | `ease_ranks.csv` |

`controls.py` is new code written from the method text and archived plans. `archive_comparison.csv` compares its counts with the
archived aggregate tables. There are no mismatches. The original campaign scripts are still not included.
`ease_adapter.py` is new code too: all 672 root ranks equal the archived ones. The BARO repeat equals the archived summary in every field except wall time.
Not covered: the LLM-inference, RE3, FSE and AnoMod probes, the archived live collection runs and the archived 256 s replay.
The transport measurement is a separate experiment on another machine. It does not repeat the archived ones.

## Run
Python 3.12 with `requirements.txt`. Get the RE2 cases with the two `download.py` recipes in folder A's primary archive, and RE1 with
`python code/download_re1.py RE1_FOLDER`. Then, from `code/`, for example:

    python phase_calibration.py phase_calibration.csv RE2_FOLDER_1 RE2_FOLDER_2 RE1_FOLDER
    python phase_summary.py phase_calibration.csv
    python controls.py re1 re1.csv RE1_FOLDER

Audit of Section 7.3 (about eight minutes on four cores; matplotlib is needed only for Figures 2 and 5):

    python download_memloss.py MEMLOSS_FOLDER
    python download_eadro.py EADRO_FOLDER
    python audit_cases.py audit_cases.csv MEMLOSS_FOLDER EADRO_FOLDER
    python audit_http.py audit_http.csv MEMLOSS_FOLDER EADRO_FOLDER
    python audit_decide.py audit_cases.csv audit
    python audit_sensitivity.py audit_cases.csv audit_sensitivity.csv

To compare the downloaded memory and packet-loss files with the ones used here, run in MEMLOSS_FOLDER:

    sha256sum -c <this folder>/results/MEMLOSS_SOURCE_SHA256SUMS

To check the hashed plan and code, run in this folder (`PLAN_AUDIT.md` is here, the five scripts are in `code/`):

    sed 's#  \(.*\.py\)$#  code/\1#' results/PLAN_AUDIT.sha256 | sha256sum -c -

Notes on `PLAN_AUDIT.md`, whose text is unchanged:
- "24 or 25 of 36" for full acquisition on SocialNetwork is imprecise. With the 720 s segment used here the count is 24 before trimming to
  complete 16 s blocks and 23 after it. The difference is one network-delay case (`post-storage-service`), which moves from rank 1 to rank 2.
  `results/eadro_trim_check.csv` lists both ranks for every Eadro case (`python eadro_trim_check.py EADRO_FOLDER eadro_trim_check.csv`).
- The secondary 60 s window was run on RE2 only. The Eadro cases have the full window only.

In `audit_*`, schedule `target` is the service-level offset, `burst` the synchronized schedule and `key` the metric-key stagger.
The downloads and the figure script were written after the plan was hashed and are not in it.

Raw traces are not redistributed.

The 300 s runs use copies of the two folder D graph scripts in which only the cap is changed (15 to 300). Their dependencies are listed in the
`versions.txt` files there. `graph_long_cap.py` finds the capped calls in two files that must be placed in each copy: `orig/results.json` is
`results.json` from the folder D archive (`graph_lingam_feasibility.zip` or `graph_circa_input_geometry.zip`), and `repeat/results.json` is
`results/lingam_repeat_15s.json` or `results/circa_repeat_15s.json` from this folder. The exact sibling folder layout is described in each script's README. For example:

    python circa_90.py circa_90.csv CIRCA_COPY 4
    python transport_f5.py transport.csv RE2_FOLDER_1 re2ob_checkoutservice_disk_1 re2ss_carts_disk_1 re2tt_ts-auth-service_disk_1
