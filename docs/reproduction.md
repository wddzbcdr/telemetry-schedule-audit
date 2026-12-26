# Reproducing the results

Run from the checkout root in a POSIX shell. Leave the evidence files untouched. Use a new destination on each run. Avoid editing CSVs in a spreadsheet, which can change delimiters or line endings. The top-level requirements include the Appendix F versions only.

## Offline checks

```sh
python3 -B scripts/verify.py
python3 -B scripts/verify.py --offline
```

The default check reads the evidence CSV as data, including its embedded reader. It validates the reader digest without executing the reader. It also compares the expanded primary folder to A050, checks repository hashes, reads nested manifests, parses Python sources and checks selected numbers. Any failed check returns a nonzero status.

The second command adds the following checks. No public traces are fetched.

- `primary/preflight.py --offline-only` checks the primary package manifest. It skips the environment and source checks.
- `primary/offline_verify.py` recomputes checks on compact derived records across seven stages.
- `Online_Resource_1/E_Supplementary_Analyses/code/test_decision_rule.py` tests synthetic intervals. Leave Python assertions enabled.
- The S25 audit uses the derived tables in A002 in a temporary directory and compares standard output with its archived reference. Its historical builder needs a separate experiment layout.

## Appendix F and figures

The archived F environment lists NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0 and Matplotlib 3.10.8. Only plotting needs Matplotlib. Install the [requirements](../requirements.txt) as shown in the root README. Package availability depends on the package index and platform. See the [test environment](verification.md) for the combination actually exercised here.

```sh
python -B scripts/verify.py --offline --rebuild
python -B Online_Resource_1/F_Paired_Comparisons/rebuild.py --out build/new-comparisons
python -B scripts/figures.py build/new-figures
```

The first command compares the 13 tables numerically with relative and absolute tolerances of 1e-9 and checks all 25 input digests exactly. The second writes fresh reductions. The third uses archived inputs, including the saved phases table. It runs the old preprocessing plotter in a temporary directory because that script writes beside its inputs. F1–F4 are historical exports outside these 14 outputs. See [Appendix F](../Online_Resource_1/F_Paired_Comparisons/README.md) for the estimands and grouping.

## Primary RE2 replay from public traces

The archived driver checks Python 3.12.16 and the full [lock file](../primary/requirements.lock.txt). The historical platform was Linux x86-64. Start with a fresh copy outside the checkout. These commands need network access, including access to the pinned RCAEval revision and wheel.

```sh
work=$(mktemp -d)
cp -R primary "$work/replay"
(
  cd "$work/replay" || exit 1
  set -e
  unset RCA_BASE
  python3.12 -m venv "$work/env"
  . "$work/env/bin/activate"
  python -m pip install -r requirements.lock.txt
  python preflight.py
  python run_pipeline.py --download-only
  python preflight.py --source
  python run_pipeline.py --run
)
```

The [driver](../primary/run_pipeline.py) runs the two baselines, imputation analyses, phase sweep, complete-block analysis and calibration. It checks derived results against archived hashes. For a small smoke run use `python run_smoke.py` instead of the final command, in a separate fresh copy. A reused directory may resume previous checkpoints. Stop on failed source hashes or unavailable pins. Record any environment deviation before interpreting a replay. The scripts include a mismatch override, which weakens the environment check.

For Figure 1, copy the pinned case directory `re2tt_ts-route-service_socket_3` from the first baseline's downloaded `source/` into `source/` beside a scratch copy of [plot_figure1.py](../Online_Resource_1/A_Datasets_Pinning_Reproduction/figure_generation/plot_figure1.py). Run that copy with PyArrow and Matplotlib available. The case supplies the metrics and injection time.

## Other data and analyses

Use a separate Python 3.12 environment with [Appendix E requirements](../Online_Resource_1/E_Supplementary_Analyses/requirements.txt). Work in a scratch copy of E. Its [run instructions](../Online_Resource_1/E_Supplementary_Analyses/README.md) give the positional inputs and outputs, including RE1, the RE2 memory/loss cohort and Eadro. The receiver replay needs the two download scripts, then `audit_cases.py`, `audit_http.py`, `audit_decide.py` and `audit_sensitivity.py`. The HTTP test uses loopback. The graph pilots have additional version and directory requirements in Appendix D. The EASE adapter depends on external software.

RCAEval Parquet revision `8b6c06a7a15bcecdbf70b611a13b789c5925dc17` and the RCAEval 1.12.3 wheel are distinct dependencies. Other sources include [Eadro](https://doi.org/10.5281/zenodo.7615394) and [MetricSifter](https://github.com/ai4sre/metricsifter/releases/tag/data-v1.0.0). Consult the individual recipes and original source terms before downloading. The seven-stage driver covers the primary cohorts only.
