# Telemetry schedules and fault localization

Reproduction materials for *Evaluating telemetry schedules for microservice fault localization under matched sampling budgets*.

How much does a sampling schedule change the service ranked first after a fault? In the 90 reference incidents, N-sigma identified the injected service in 75 cases under staggered sampling and 83 under synchronized sampling. Leaving the initial gaps missing changed the counts to 78 and 79. The same incidents appear in both comparisons.

[Read the results and evidence guide](evidence/README.md) · [Find a table or figure](docs/paper-map.md) · [Run the analyses](docs/reproduction.md) · [See what was checked](docs/verification.md)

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

## Where to look

| Path | Purpose |
| --- | --- |
| [primary](primary/) | Browse the primary experiment code, pinned inputs, configuration, compact data and original checks. This is an exact expansion of A050. |
| [Online_Resource_1](Online_Resource_1/) | The full review package. Paths and embedded ZIP files stay in place because several scripts depend on them. |
| [Supplementary analyses](Online_Resource_1/E_Supplementary_Analyses/) | Calibration, graph methods, receiver experiments, case records and decision rule. |
| [Paired comparisons](Online_Resource_1/F_Paired_Comparisons/) | Reconstruction script, input digests, tables and case–phase transitions. |
| [evidence](evidence/) | The supplied guide, three original PNG files and the unchanged [CSV](evidence/OR1_02_Evidence.csv). Download the CSV if the web preview is incomplete. |
| [File index](docs/files.csv) | Each evidence ID with its path, size and SHA-256. |
| [scripts](scripts/) | Packaging checks, manuscript spot checks and a figure runner. |

## Interpretation and reuse

The receiver experiment uses **service offsets** and a separate set of 90 RE2 memory/loss and 36 SocialNetwork incidents. With a 64-record queue, synchronization sometimes left too few readings to rank the target. The ranking comparison then failed the coverage requirement. The [paper map](docs/paper-map.md) separates this experiment from the reference comparison above.

The package excludes raw third-party traces and full per-metric checkpoints. Some historical experiments survive only as summaries. The manuscript is distributed separately. No publication or independent replication is implied.

The [study notice](Online_Resource_1/LICENSE.txt) specifies MIT for study code and CC BY 4.0 for author-created derived tables, logs, plans and documentation. Third-party terms remain in effect. The archived notice withholds the author's name for review. Preserve the applicable copyright and attribution notices when preparing a public release. The anonymous review labels in archived files describe that copy and do not specify the journal's peer review policy.
