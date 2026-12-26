# Telemetry schedules and fault localization

Reproduction materials for *Evaluating telemetry schedules for microservice fault localization under matched sampling budgets*.

How much does a sampling schedule change the service ranked first after a fault? In the 90 reference incidents, N-sigma identified the injected service in 75 cases under staggered sampling and 83 under synchronized sampling. Leaving the initial gaps missing changed the counts to 78 and 79. The same incidents appear in both comparisons.

[Read the results and evidence guide](evidence/README.md) · [Find a table or figure](docs/paper-map.md) · [Run the analyses](docs/reproduction.md) · [See what was checked](docs/verification.md)

## Why is there only one Online Resource?

The study originally grouped all six appendices into **one** collection called [Online Resource 1](Online_Resource_1/). The number identifies that collection. There is no Online Resource 2 in this study. The name stays in place so that the file index, scripts and archived checksums still work. References to Appendices A–F in the paper point to the folders below.

| Appendix | What to look for |
| --- | --- |
| [A](Online_Resource_1/A_Datasets_Pinning_Reproduction/) | Data versions and checksums, the main RE2 analysis package (A050), figure scripts and audit tools. |
| [B](Online_Resource_1/B_Phase_Endpoint_And_Opportunity_Controls/) | Sampling phases, window boundaries, measurement opportunities, traffic and live collection tests. |
| [C](Online_Resource_1/C_Mechanism_Case_Studies_And_Initialization/) | How initial gaps and baseline calibration change metric scores and service rankings. |
| [D](Online_Resource_1/D_Cross_Suite_And_Secondary_Probes/) | RE1, alternative metric sets and exploratory tests of other diagnostic methods. |
| [E](Online_Resource_1/E_Supplementary_Analyses/) | Additional analyses, replacement scripts, graph runs, receiver experiments and case-level results. File E064 includes the Table 7 boundary check at rows 159, 160 and 161. |
| [F](Online_Resource_1/F_Paired_Comparisons/) | Paired comparisons, Tables F1–F4 and a script to rebuild summary tables from saved records. |

## Why are there four other folders?

These folders make the same study easier to read, run and check. They add no new incidents. For example, to trace a number in Table 7, start in the [paper map](docs/paper-map.md), find E064 in the [file index](docs/files.csv), then open the [results table](Online_Resource_1/E_Supplementary_Analyses/results/metricsifter_table7.csv) and select boundary 160.

| Folder | When to use it |
| --- | --- |
| [docs](docs/) | Find a paper result, look up an evidence ID, read the run instructions or see the verification record and its limits. |
| [primary](primary/) | Read or run the seven-stage RE2 workflow without unpacking A050. All 152 files match the contents of that ZIP in Appendix A. They include the study scripts, configuration, source lists and compact derived records. |
| [evidence](evidence/) | Read the [results guide](evidence/README.md) with its three figures. The [CSV](evidence/OR1_02_Evidence.csv) encodes the contents of all 348 files in Online Resource 1 across 64,877 rows including the guide row. It is a single-file copy of the collection. The “02” in its name belongs to the export filename. You can work directly from the folders without decoding it. |
| [scripts](scripts/) | Run the repository tools. `verify.py` checks integrity and calls the study checks, `check_results.py` compares selected reported values, and `figures.py` runs the plotting scripts for Figures 2–6. |

## Where did the files come from?

**Public inputs from other projects.** The main replay downloads the [RCAEval Parquet data at a fixed revision](https://huggingface.co/datasets/phamquiluan/RCAEval/tree/8b6c06a7a15bcecdbf70b611a13b789c5925dc17) and the [RCAEval 1.12.3 software distribution](https://pypi.org/project/rcaeval/1.12.3/) separately. Other analyses use [MetricSifter traces](https://github.com/ai4sre/metricsifter/releases/tag/data-v1.0.0) and [Eadro traces](https://doi.org/10.5281/zenodo.7615394). The repository includes source identifiers, checksums and notices such as the [RCAEval license](primary/rca_rank_heldout90_v1/RCAEval_LICENSE.txt). Obtain raw traces, package wheels and external implementations such as EASE-RCA from their providers. See the [individual recipes](docs/reproduction.md) for inputs beyond the main replay.

**Work done for this study.** The study materials include case selections, sampling and queue simulations, analysis plans, code to run or adapt published methods, checks and plotting routines. Running the analyses produced the rankings, paired records, tables, plots and logs. The local collection and HTTP tests produced their own measurements. The paper describes AI assistance with programming, analysis and writing. Some historical scripts are missing. Appendix E identifies later reconstructions, and the [verification record](docs/verification.md) explains what can be checked from saved results.

**Packaging for readers.** The CSV and evidence guide organize the study files for distribution. The three guide images are copies of A033, C068 and D034. The top-level documentation, expanded primary folder, verification utilities and repository checksums help readers navigate and validate this version. Keep the eight ZIPs inside Online Resource 1 intact.

## A worked comparison

![N-sigma hits at the reference offsets and under different metric orders, for full and 60-second windows](evidence/figure4-preprocessing-sensitivity.png)

*Figure 3 in the manuscript.* The left panels compare sampling schedules in 90 disk and socket cases. The right panels compare two orders of staggered sampling in 72 CPU and delay cases. The filename retains an earlier figure number.

## Start here

Run these commands from the repository root in a fresh checkout. Python 3.12 is recommended. The first command uses only the standard library and needs no network connection.

```sh
python3 -B scripts/verify.py --offline
```

It checks the evidence CSV against all 348 files in the review copy, verifies the eight internal archives, checks selected manuscript values, and runs the primary offline checks, the S25 audit and the decision-rule tests. A successful primary check reports 59,204 checks on compact records.

To recompute the comparisons in Appendix F from saved observations, use a separate environment.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -B scripts/verify.py --rebuild
python -B scripts/figures.py build/figures
```

The last command needs a new destination. It redraws Figures 2–6. Figure 1 needs a raw trace. To recreate the seven primary RE2 stages, use the [raw replay instructions](docs/reproduction.md) in a separate working copy.

## Interpretation and reuse

The receiver experiment uses **service offsets** and a separate set of 90 RE2 memory/loss and 36 SocialNetwork incidents. With a 64-record queue, synchronization sometimes left too few readings to rank the target. The ranking comparison then failed the coverage requirement. The [paper map](docs/paper-map.md) separates this experiment from the reference comparison above.

The package excludes raw third-party traces and full per-metric checkpoints. Some historical experiments survive only as summaries. The manuscript is distributed separately. No publication or independent replication is implied.

The [study notice](Online_Resource_1/LICENSE.txt) specifies MIT for study code and CC BY 4.0 for author-created derived tables, logs, plans and documentation. Third-party terms remain in effect. The archived notice withholds the author's name for review. Preserve the applicable copyright and attribution notices when preparing a public release. The review labels describe the archived files. This GitHub repository is public and identifies its owner.
