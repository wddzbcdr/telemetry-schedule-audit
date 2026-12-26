# Plan: applying the paired audit to cases this study had not analyzed

Written 26 December 2026 before any sampled schedule was scored on these cases. Hashed in `results/PLAN_AUDIT.sha256` together with the code.

## What was known
- RE2 MEM and LOSS: nothing had been scored in this study. The RE1 suite contains memory and loss faults on the same three applications, and its results were known. So were all RE2 results on the other four fault types.
- Eadro (Lee et al., ICSE 2023; doi 10.5281/zenodo.7615394; other laboratory). To choose a usable normal period, FULL acquisition only was scored on it. The gaps between injected faults (about 35 s and 115 s) are too short, and the first fault of each recording has 3 s before it. Normal data therefore come from the fault-free recordings of the same system. Full acquisition ranked the injected service first in 24 or 25 of 36 SocialNetwork cases. On TrainTicket it did so in all 27 CPU cases and at most 1 of 54 others (720 s), so that cohort is at ceiling or floor. It is reported as secondary.
- PetShop (Hardt et al., 2024) was inspected and not used: its incidents have five rows at five-minute cadence, so a four-row block leaves at most two readings per key.
- The 64-record queue and the four-times service rate are those of the earlier receiver test. It was known there that a synchronized TrainTicket batch overflows. The outcome of question 2 on RE2 is therefore partly foreseeable.

## Cohorts
1. RE2-ML: all 90 RCAEval RE2 MEM and LOSS cases, pinned revision 8b6c06a7. No exclusions.
2. SN: all 36 Eadro SocialNetwork faults. Normal: first 720 s of the first fault-free recording. Scored: the 120 s fault, spliced directly after it. Causal carry crosses the splice.
3. TT (secondary): all 81 Eadro TrainTicket faults, same construction, 600 s fault.
Traces are cut to complete 16 s blocks.

## Schedules (period 16 s, same keys per block)
A = service-level offset: all selected keys of a service at offset (SHA-256(service) + r) mod 16. B = synchronized at phase r. Rotations r = 0..15.
Secondary: metric-key stagger with rotation r against B. Full acquisition for context.

## Link
Each second one export request carries that second's finite readings, services in catalog order. The receiver serves records at four times the mean planned load. It holds at most L records including the one in service and drops the rest of a batch.
Question 1: L = 100,000. Question 2: L = 64. The ranker sees only the records that were accepted, at their acquisition times.
All rotations use a queue model in trace time. At r = 1 every case also passes through real loopback HTTP requests with trace-time queue accounting. The accepted records must be identical, and the bytes are counted there. This is not a wall-clock latency or CPU measurement.

## Scoring
Primary: N-sigma, all rows after injection, each arm's own reconstructed values and eligible metrics. Representations: carry then initial zero; carry without initial zero. Outcome: injected service ranked first. A case without a ranking of the injected service counts as a miss.
Secondary: RobustScaler (BARO ranking component); first 60 s; metric-key stagger.

## Decision (Algorithm 1), once per primary cohort and question
- Comparison set: A against B under the two representations.
- Support: equal key multisets in every block, and in each arm at least 95% of case-rotation pairs in which the injected service has an eligible metric. Otherwise UNSUPPORTED.
- Difference per case: mean over 16 rotations of (A hit minus B hit).
- Interval: two-sided 95% t interval for the mean over cases, treating target-service groups as clusters within system-by-fault strata, degrees of freedom = groups minus strata. The grouped bootstrap of the article (10,000 draws, seed 20261225) is a sensitivity analysis.
- Margin 5 percentage points. No tuning after the results; every outcome is reported.
- ADVANTAGE and NO PRACTICAL DIFFERENCE need every comparison to hold, so testing two representations does not raise their error rate. REPRESENTATION-CONDITIONED can arise from either pair and has no such control. Nothing is adjusted across cohorts and questions.

## Limits fixed in advance
The faults are public recordings, not new incidents. Fixing the plan locally is not external registration. Eadro normal data come from another recording, so its accuracy is not comparable with published Eadro results.
