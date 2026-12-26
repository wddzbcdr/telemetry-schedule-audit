# Online Resource 1 — Telemetry schedules and fault localization

Supplement to *Evaluating telemetry schedules for microservice fault localization under matched sampling budgets* (Performance Evaluation).

## 1. Using this README

Read the tables below for the main comparisons. To check a result, open `OR1_02_Evidence.csv` and filter the `id` column using the evidence codes beside each table. Section 8 lists the files by topic. Section 9 explains how to verify the CSV and restore the study files if you want to run the scripts.

**Figures.** Keep the three PNG files in the same folder as `README.md`. If an image does not appear, open the file named beneath the image. Each original PNG is also in the CSV under the ID shown with the filename.

**Reference results.** The reference study used 90 cases. With zeros in the initial gaps, N-sigma ranked the injected service first in 75 cases under staggered sampling and 83 under synchronized bursts. Leaving the gaps missing changed the counts to 78 and 79, respectively.

### What counts as a hit

A hit means the injected service ranked first. Each schedule uses the same incidents, so varying the phase, the treatment of missing values or the metric does not add cases. The reference study staggers individual metric keys. The receiver study staggers services and tracks how often the target remains eligible for ranking.

| Question | Section | Evidence IDs in the CSV |
| --- | --- | --- |
| Which metrics and time windows enter the reference counts? | 2 | B012, B013, B029, F003, F010, F015 |
| How does the normal fit affect rankings when post-fault readings stay fixed? | 3 | C001–C006, E025, E066, F004, F011 |
| Does the receiver retain enough data to rank the target? | 4–5 | E003, E006–E009, E040–E045, F018–F023 |
| How do the results vary across rankers and metric catalogs? | 6–7 | C007, D026, D053, E048, F002, F014, F017 |
| Where are the source files and how can I check them? | 8–9 | R001–R003, F001, F006, F008, F020 |

### About the data

Tables F1–F4 and the three figures use the original study records. Some values are rounded for display. The CSV retains the source values.

The CSV includes all the anonymized files. You can read individual records without a folder structure. The reader in the CSV restores the folders that the analysis scripts expect.

This edition adds no incidents or experimental runs. Some checks use the saved results. Others require a separate download of public data.

## 2. Endpoints and candidate eligibility

The reference study covers 90 disk and socket incidents from RCAEval RE2. Both schedules repeat every 16 seconds. RR staggers metric keys at rotation 0. B samples them together at phase 1. The original window can end partway through a block.

### Table F2. Cases with the injected service ranked first, out of 90

| Ranker and window | Full acquisition | Stagger16 | Burst 1 | Burst 8 |
| --- | ---: | ---: | ---: | ---: |
| N-sigma, full | 76 | 75 | 83 | 82 |
| N-sigma, known 60 s | 83 | 84 | 86 | 86 |
| BARO, full | 30 | 31 | 32 | 32 |
| BARO, known 60 s | 62 | 62 | 63 | 62 |

**Evidence · F003, B013, B029.** “Known 60 s” starts at the known injection time. BARO refers to its ranking component. Full acquisition uses a different sampling budget.

### Scheduled samples and finite readings

| Window | End | Arm | Post s | Planned post | Finite total | Hits |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Full | original | RR | 721 | 656,831 | 1,304,502 | 75 |
| Full | trim | RR | 720 | 655,920 | 1,303,600 | 75 |
| Full | original | B | 721 | 655,920 | 1,303,522 | 83 |
| Full | trim | B | 720 | 655,920 | 1,303,522 | 83 |
| First 60 s | original | RR | 60 | 54,660 | 705,934 | 84 |
| First 60 s | trim | RR | 48 | 43,728 | 695,071 | 81 |
| First 60 s | original | B | 60 | 58,304 | 709,504 | 86 |
| First 60 s | trim | B | 48 | 43,728 | 695,016 | 82 |

**Evidence · F010.** Each row includes 655,920 planned samples before the fault. “Finite total” covers both periods. Trimming keeps only complete 16-second blocks. Equal numbers of planned samples can yield different numbers of finite readings.

### N-sigma with the same eligible metrics across schedules

| Window | Representation | RR own | B own | RR common | B common |
| --- | --- | ---: | ---: | ---: | ---: |
| Full | Carry, then zero | 75 | 83 | 74 | 82 |
| Full | Carry, gaps missing | 78 | 79 | 78 | 79 |
| Full | Observed only | 77 | 78 | 77 | 78 |
| 60 s | Carry, then zero | 84 | 86 | 83 | 84 |
| 60 s | Carry, gaps missing | 84 | 82 | 84 | 82 |
| 60 s | Observed only | 84 | 82 | 84 | 82 |

**Evidence · F015, F013, E013, E055.** “Own” uses each condition’s eligible metrics. “Common” keeps only metrics eligible under both schedules and all three representations. Both approaches use the original window endpoints.

## 3. Fitting the pre-fault baseline

For each schedule, the analysis holds the observed post-fault readings fixed and varies the pre-fault fit. It fills initial gaps with zeros, uses a shared oracle with extra data from dense sampling, or leaves the gaps missing.

### Table F3. Hit counts and phase averages with fixed post-fault readings

| Policy or contrast | Initial zero | Shared oracle | Gap missing |
| --- | ---: | ---: | ---: |
| RR16 | 132 | 143 | 143 |
| Burst phase 1 | 147 | 143 | 142 |
| RR minus burst | -15 | 0 | +1 |
| Full acquisition | 140 | 140 | 141 |
| RE2 mean (162): RR16 | 141.69 | 144.19 | 143.88 |
| RE2 mean: burst | 147.25 | 144.00 | 143.50 |
| RE2: RR minus burst | −5.56 | +0.19 | +0.38 |
| RE2: one schedule only | 12.44 | 2.06 | 2.25 |
| RE1 mean (375): RR16 | 291.25 | 269.94 | 269.13 |
| RE1 mean: burst | 308.25 | 269.56 | 269.25 |
| RE1: RR minus burst | −17.00 | +0.38 | −0.125 |
| RE1: one schedule only | 44.88 | 6.88 | 24.38 |

**Evidence · F004.** Rows 1–4 use metrics eligible under all four masks at the original endpoints for 162 RE2 cases. Later rows use matched rotations, complete blocks and pair-specific eligibility. “One schedule only” counts cases where just one schedule scored a hit. RE2 includes 90 disk/socket and 72 CPU/delay cases.

### Difference in hit rates between staggered and burst sampling

| Cohort | Fit | Base | New | Change | 95% range |
| --- | --- | ---: | ---: | ---: | ---: |
| RE2 | Oracle | −3.43 | +0.12 | +3.55 | 1.89 to 5.25 |
| RE2 | Missing | −3.43 | +0.23 | +3.67 | 2.04 to 5.29 |
| RE1 | Oracle | −4.53 | +0.10 | +4.63 | 3.27 to 5.97 |
| RE1 | Missing | −4.53 | −0.03 | +4.50 | 3.03 to 5.95 |
| RE2 excl. TT | Oracle | −1.33 | +0.17 | +1.50 | −0.29 to 3.36 |
| RE2 excl. TT | Missing | −1.33 | +0.29 | +1.62 | −0.12 to 3.36 |
| RE1 excl. TT | Oracle | −1.43 | +0.10 | +1.525 | 0.43 to 2.65 |
| RE1 excl. TT | Missing | −1.43 | +0.08 | +1.50 | 0.08 to 3.03 |
| RE2 TT only | Oracle | −7.64 | +0.00 | +7.64 | 4.28 to 11.23 |
| RE2 TT only | Missing | −7.64 | +0.12 | +7.75 | 4.28 to 11.34 |
| RE1 TT only | Oracle | −10.75 | +0.10 | +10.85 | 7.45 to 14.15 |
| RE1 TT only | Missing | −10.75 | −0.25 | +10.50 | 7.10 to 13.75 |

**Evidence · F011, E025, E066–E067.** Values are in percentage points. TT means TrainTicket. Each gap is stagger minus burst. “Change” subtracts the initial-zero gap from the alternative gap before rounding.

The analysis averages matched rotations per incident. The 2.5th and 97.5th percentiles come from 10,000 resamples of service groups within each system and fault type (seed 20261225).

## 4. Target eligibility at the receiver

A staggers services over each 16-second block. B sends a single burst. In each complete block, both schedules sample each key the same number of times. The receiver serves records at four times the mean planned rate. Its capacity includes the record in service and is either 100,000 or 64 records.

### Table F4. Receiver results with initial gaps filled or left missing

| Cohort / queue | Gap | Full | Hits A | Hits B | A − B, pp (95% interval) | Support A / B |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| RE2 / ample | Zero | 74 | 65.81 | 67.25 | −1.60 (−3.30 to +0.10) | 100% / 100% |
| RE2 / ample | Missing | 73 | 71.69 | 71.38 | +0.35 (−0.23 to +0.93) | 100% / 100% |
| SN / ample | Zero | 23 | 15.25 | 15.00 | +0.69 (−1.41 to +2.80) | 100% / 100% |
| SN / ample | Missing | 23 | 19.50 | 19.81 | −0.87 (−2.67 to +0.94) | 100% / 100% |
| RE2 / 64 | Zero | – | 65.81 | 56.44 | +10.42 (+1.51 to +19.32) | 100% / 73.3% |
| RE2 / 64 | Missing | – | 71.69 | 56.00 | +17.43 (+6.77 to +28.09) | 100% / 73.3% |
| SN / 64 | Zero | – | 15.25 | 12.75 | +6.94 (−1.12 to +15.01) | 100% / 83.3% |
| SN / 64 | Missing | – | 19.50 | 15.94 | +9.90 (−1.44 to +21.23) | 100% / 83.3% |

**Evidence · F005, F018.** RE2 covers 90 memory and packet-loss cases. SN covers 36 Eadro SocialNetwork cases. “Full” gives the full-acquisition count where available. Hits A and B are averages over 16 rotations. An absent target counts as a miss. The next table gives the outcomes for F4.

### When the comparison is valid

Under each treatment of initial gaps, both schedules must retain an eligible target in at least 95% of case–rotation pairs. With 64 slots, B reaches only 73.3% on RE2 and 83.3% on SN. The positive differences therefore cannot establish an advantage for A.

| Cohort | Receiver | Planned 5 pp margin | Exploratory 3 pp margin |
| --- | --- | --- | --- |
| RE2 | Ample | No practical difference | Inconclusive |
| RE2 | 64 slots | Unsupported | Unsupported |
| SN | Ample | No practical difference | No practical difference |
| SN | 64 slots | Unsupported | Unsupported |

**Evidence · E003, E014, E036, E044, F016.** The five-point margin reflects an operational choice. Once eligibility is sufficient, all intervals must fall within the margin to conclude that there is no practical difference. E014 gives the full rule.

### Interval estimates

For full-window N-sigma, the analysis averages A minus B within cases, then across cases. The two-sided 95% t intervals use target-service clusters within system-by-fault strata, with 24 degrees of freedom for RE2 and 33 for SN. The study plan was kept locally without external preregistration.

SN uses a separate fault-free recording for the baseline, which limits direct comparisons with published Eadro accuracy. E003 records the plan and what was known in advance.

## 5. Phase effects, record loss and HTTP traffic

Large differences at individual phases can average out. The table shows the range over 16 rotations with ample receiver capacity. The fourth column counts rotations where the absolute difference exceeded five percentage points.

| Cohort / gap | Minimum, pp | Maximum, pp | Above 5 | A-only hits | B-only hits | Pairs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RE2 / zero | −8.89 | 3.33 | 2 | 41 | 64 | 1440 |
| RE2 / missing | −1.11 | 2.22 | 0 | 16 | 11 | 1440 |
| SN / zero | −19.44 | 16.67 | 8 | 44 | 40 | 576 |
| SN / missing | −11.11 | 11.11 | 12 | 38 | 43 | 576 |

**Evidence · F018–F019.** Each pair represents one case at one rotation. The same incidents appear at every rotation.

### Queue capacity and lost hits under burst sampling

| System | Synchronized | Key offsets | Service offsets | Capacity interval |
| --- | ---: | ---: | ---: | ---: |
| Online Boutique | 64 | 4 | 26 | 26–63 |
| Sock Shop | 64 | 4 | 18 | 18–63 |
| TrainTicket | 368 | 23 | 51 | 51–367 |
| SocialNetwork | 80 | 5 | 21 | 21–79 |

**Evidence · F012.** Queue depth includes the record in service. At every capacity in the indicated range, including both endpoints, A loses no records and B loses at least one under the modeled order and rate. Target eligibility is a separate check.

| B only | Ample hits | 64 hits | Lost eligibility | Lost rank | New hits | Net loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RE2 / zero | 1076 | 903 | 183 | 0 | 10 | 173 |
| RE2 / missing | 1142 | 896 | 262 | 0 | 16 | 246 |
| SN / zero | 240 | 204 | 43 | 1 | 8 | 36 |
| SN / missing | 317 | 255 | 70 | 0 | 8 | 62 |

**Evidence · F021–F022.** Each row matches cases and rotations across receiver capacities with B held fixed. The first row gives 183 + 0 − 10 = 173 net lost hits on RE2 with initial zeros. In that row, every lost hit was due to a target becoming ineligible.

### Loopback HTTP at rotation 1

| Cohort | GET each | POST A | POST B | Bytes A | Bytes B | Increase |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RE2 | 239,345 | 81,970 | 8,072 | 170,485,023 | 155,169,062 | 9.87% |
| SN | 22,464 | 14,976 | 1,872 | 21,964,806 | 19,255,582 | 14.07% |

**Evidence · E008, E043, F023.** Increase = 100 × (A bytes / B bytes − 1). The loopback test measured bytes and used trace timestamps for admission. It did not measure production CPU use, network latency or physical sensor cost.

## 6. Sensitivity checks and ranking failures

### Table F1. Sensitivity checks from the original analysis

| Study setting | Descriptive finding | Limit on interpretation |
| --- | --- | --- |
| EASE metric-only adapter (72 independent-order cases) | Long window (600 rows before and up to 600 after the injection) 63/72 for all four masks; short horizon 41/72 full vs 13/72 stagger, 20/72 and 18/72 bursts | Different temporal evidence score; not proof of same normal-scaler mechanism |
| GPU inference target-pod cases (120 in controlled LLM serving) | Apparent full-window RR4 advantage 86 vs 68 becomes 69 vs 68 after terminal complete-block control; phase-matched results mixed; period16 observed-only 1,440 empty | Both genuine observations and opportunities change at endpoint; three distinct target pods, not hardware causal roots |
| RE3 code-fault, FSE and AnoMod screens | RE3 (21 cases): full acquisition ranks the root first in 3 with Epsilon-Diagnosis and 18 with N-sigma. FSE has multi-root labels: full standard any-root top-one 2/10; AnoMod full zero on four cases | Exploratory only; no population inference or universal RCA ranking claim |
| Pairwise association and transport | Equal marginal opportunities can omit contemporaneous pairs; lower scheduled peak need not reduce bytes | Different outcome, not evidence of this scaler relationship or physical production cost |
| Own-process live pilot (8 runs) | 896 actual process-group stat reads, no missed 1-second read deadlines, all schedules rank simple perturbed process highest | Null ranking distinction, controlled strong target, no production fault or per-metric hardware cost |
| Small own-process loopback service lab (one complete, one partial) | In the complete middle-delay case, sorted RR4 N-sigma target rank 2 becomes 1 when leading zeros are excluded; actual target post maximum unchanged at 44.79 ms and 17 common candidates | Three-service local workload; a fixed safety stop on the partial second case prevents claim of a complete four-condition experiment (Appendix B); offline masks, no deployed accuracy or cost |

**Evidence · F002, C007.** This table retains the original wording. Only summaries are available here for RE3, FSE and AnoMod. The studies differ in how they define trials, schedules and targets.

### CIRCA with a 300-second time limit

| Input | Valid rankings | Errors | Timeouts | Valid with deficient rank |
| --- | ---: | ---: | ---: | ---: |
| Stagger16 | 36 | 54 | 0 | 5 |
| Burst 1 | 1 | 89 | 0 | 1 |
| Full | 35 | 34 | 21 | 14 |

**Evidence · E010, E048, E061, F014.** Each input covers the same 90 cases. The last column counts valid rankings for which the numerical rank of the input matrix was below its column count. A valid ranking can still miss the injected service.

### Source records

The EASE adapter and its 72-case summary are in E019 and D020. D006 and D012 list GPU inference results before and after the endpoint adjustment. B054 contains the live pilot. B044 and B047 cover the loopback service study, including the partial run.

## 7. Metric catalogs and rankings

The top metric can change with the catalog even under full acquisition. This MetricSifter comparison uses the same Sock Shop and TrainTicket incidents throughout, with initial zeros and the adapted BARO ranker.

| System | Cases | Small hits | Shared hits | Medium hits | Node wins, small |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sock Shop | 80 | 0 | 30 | 40 | 77 |
| TrainTicket | 42 | 0 | 8 | 25 | 39 |

**Evidence · D053–D054, D060, F017.** “Node wins” counts top-ranked metrics with the prefix `n-` in the small catalog, regardless of whether the target service ranked first.

### Pre-fault variance and the maximum score

![Theoretical variance ratios and observed changes in the maximum standardized score after filling initial gaps with zeros](./SFig_mixture_audit.png)

**Image file** · `SFig_mixture_audit.png` (CSV ID `C068`)

**Evidence · C009, C012, C019, C068.** Left, a theoretical example. Right, 67,722 repeated case–policy–metric records with initial gaps in the shared catalog. Scores use fixed post-fault readings and retain the guard for near-constant features.

### RE1 with a fixed metric catalog

![RE1 hit differences between staggered sampling and burst phase 1, by scoring window and by system](./S44_re1_effect.png)

**Image file** · `S44_re1_effect.png` (CSV ID `D034`)

**Evidence · D026, D034.** For each policy, the 375-case analysis holds post-fault observations fixed. With initial zeros, the full-window differences total 2 + 5 − 29 = −22 hits. The figure shows a phase-1 comparison. Section 3 averages matched rotations.

## 8. Finding the source files

The first letter of each CSV `id` identifies the root files or one of the six study sections. Use the `id` to distinguish files with the same name. Filter `part` to `1` for one row per file plus `GUIDE`. Each file’s first row gives its path, size in bytes and SHA-256 checksum.

| IDs | Contents | Start here |
| --- | --- | --- |
| R001–R003 | Terms, study guide and file checksums | R002 for scope and legacy paths |
| A001–A050 | Sources, offline tools, figure code and checks | A050 for the primary replay recipes |
| B001–B059 | Endpoint, phase and opportunity controls | B029 for per-case reference records |
| C001–C070 | Calibration, numerical guards and prehistory | C007 for protocols and negative results |
| D001–D068 | Cross-suite transfer and secondary probes | D026 for RE1 and D053 for catalog scope |
| E001–E075 | Additional analyses and receiver audit | E003 for the plan and E014 for the rule |
| F001–F023 | Evidence map, four tables and paired analyses | F001 for the 18 claim-to-source entries |

### Reference and ordering experiments

![N-sigma top-one counts under different treatments of missing readings in the reference and ordering experiments](./figure4-preprocessing-sensitivity.png)

**Image file** · `figure4-preprocessing-sensitivity.png` (CSV ID `A033`)

**Evidence · A032–A033.** The 90-case reference experiment and the 72-case ordering experiment compare different schedules. The 72-case panels compare service-balanced and sorted staggering. Each initialization reuses the same incidents.

### Earlier versions

R002 and F001 link the files to manuscript tables and figures. A049 checks 141 claims from an earlier draft. The S23 pre-extension checksum and E037 refer to earlier versions, so some hashes differ from current ones. A checksum can verify file contents but cannot date an analysis decision.

## 9. Checking the evidence CSV

Keep the original `OR1_02_Evidence.csv` file. It uses UTF-8 and contains 64,877 data rows, including one `GUIDE` row. Saving it again in a spreadsheet can change the file. Check its checksum before running any code.

```text
CSV SHA-256     35dce53ff66e14052b60d19892df1a2095ba645ac36cc7f98bb81d947c792703
Reader SHA-256  a7424f30758aceb53783d65bbee859e130824507571fd348f885943c452fb303
```

### Reading individual records

Filter by `id` and read the `content` fields in `part` order, starting with the lowest number. For the 107 CSV files, strip the leading `|` from each field. The first part is the header. F023 contains the two HTTP rows and F019 the 128 rotation differences. You can ignore the `path` column here.

`lineLF` and `lineCRLF` indicate the original line endings. Each `utf8` fragment is a JSON string. Each `base64` field starts with `|` followed by an independently encoded block. The 23 binary files retain their exact review contents, including eight ZIPs, nine compressed tables, three PDFs and three PNGs.

### Restoring the files with Python 3 (optional)

Put the CSV in an empty folder. Save the code below as `extract.py` in that folder and run `python3 extract.py`. Before running `reader.py`, inspect the script and check its hash against the reader checksum above.

```python
import csv, json, pathlib
with open("OR1_02_Evidence.csv", encoding="utf-8-sig", newline="") as f:
    row = next(csv.DictReader(f))
assert row["id"] == "GUIDE"
with open("reader.py", "xb") as out:
    out.write(json.loads(row["content"]).encode("utf-8"))
```

Run these commands in a terminal from the same folder. The reader checks the sizes and hashes of all 348 files, verifies the manifest and restores the folders. The last command needs the packages listed in F009.

```sh
python3 reader.py OR1_02_Evidence.csv
cd Online_Resource_1
python3 F_Paired_Comparisons/rebuild.py
```

F008 checks 13 CSVs with a tolerance of 1e−9 and requires an exact match for the 25 input hashes. For the primary offline checks, extract A050 separately. In that folder, run `python3 preflight.py --offline-only` and `python3 offline_verify.py`. Leave the internal ZIPs in place for scripts that read them directly.

### What the files cover

The files support offline checks and the documented replay steps. A full rerun of every experiment would require additional material. Raw traces, wheels and complete per-metric checkpoints are external. Some earlier tests have only summaries or reconstructed code. See R002, E005 and F006 for details.

R001 gives the MIT and CC BY 4.0 terms for this study. Third-party notices still apply, including the RCAEval credit to Luan Pham. This review copy reorganizes the files and omits identifying details. The analyses are unchanged.
