# Automated checks before submission (24 December 2026)

These scripts were written and run by Claude Opus 5.6 (Anthropic), an AI tool. They are machine checks, not independent human replication.

- `verify_manuscript_claims.py` compares values printed in the manuscript with the evidence in Appendices A-D. Run `python verify_manuscript_claims.py <folder that holds the four appendix folders> report.csv`. Level R is recomputed from per-case rows, level T is compared with an archived aggregate, level A is an algebraic check. The report of the run is `claims_report.csv`.
- `independent_table7_from_raw.py` recomputes Table 7 from the raw MetricSifter archives with code written only from the method description. `table7_and_boundary_recomputed.csv` holds its output, including the row 159 and 161 boundary sensitivities.
- `scorer_parity.py` compares the study scorer with the ranking functions in the pinned RCAEval 1.12.3 wheel on 300 synthetic traces per scaler.

RE1 and RE2 raw traces were not re-scored in these checks. The recipes in `primary_raw_to_table_source_and_recipes.zip` retrieve those traces and rerun the primary campaigns.
