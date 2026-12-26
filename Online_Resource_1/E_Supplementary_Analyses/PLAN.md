# Supplementary analyses, plan fixed before any of the outputs below were computed

Written by Claude Opus 5.6 on 25 December 2026, at the author's request for further experiments.
All data are public and were already used in the paper. There are no new incidents. The published results
were known when this plan was written, so everything here is post hoc and exploratory.
No outcome is dropped, whatever its direction.

## Part A. Reconstruction of controls whose scripts are not in Online Resource 1
New code written from the method text and the archived plans. It imports no study script.
Archived aggregate counts are the comparison target. Every mismatch is reported.
A1 RE1, 375 cases: four schedules, two horizons, N-sigma and BARO, canonical and no-zero, held and actual post values, one common
   catalog across the 16 conditions. Exact grouped-resampling limits (Section 6.1).
A2 RE2, common eligibility across two schedules and three representations (Section 5.2).
A3 RE2, cold reset against carried 64-step prehistory (Section 5.4.2, Table 6).
A4 RE2, forward-fill, backward-fill, then zero (Section 5.4.3).
A5 RE2, numerical-origin shift (Section 5.4.4).
A6 RE2, marker offsets of 0, 3, 15 and 30 s with fixed post values (Section 7.3).
A7 MetricSifter, Table 7 and the medium view, with the script already in Online Resource 1.

## Part B. New analyses
B1 Calibration replacement at every phase. Section 5.4.1 tests the shared dense-normal scaler for one stagger and
   one main burst phase only. Repeat it for all 16 matched pairs (stagger rotation r, burst phase r) on all 162 RE2 cases and all
   375 RE1 cases. Full window trimmed to complete 16-step blocks. N-sigma. Within a pair, the catalog is the intersection of
   metrics eligible under both schedules, with canonical, no-zero and dense-normal calibration. Post values are the actual
   samples. Primary summary: mean over the 16 pairs of the stagger-minus-burst top-one difference, by calibration, by suite and
   by system, with exact or simulated grouped-resampling limits (whole target-service groups in system-by-fault strata).
   Also report the fixed reference stagger (r = 0) against each burst phase.
B2 Location or scale. On the same pairs and catalogs, use the dense-normal mean with the schedule's canonical scale, and the
   canonical mean with the dense-normal scale. This shows which fitted quantity carries the contrast. No threshold is tuned.
B3 Input geometry with a full-acquisition control. Section 6.2 states that no such control exists. Repeat the audit on the 90
   cases with full acquisition added, using the same preprocessing and rank tolerance. Report every case. Repeat on the other
   72 RE2 cases. Sensitivity: relative tolerance 1e-10 in place of machine epsilon times dimension.

Resampling: 10,000 draws, seed 20261225, for B1 and B2; exact enumeration for single integer-valued contrasts.
