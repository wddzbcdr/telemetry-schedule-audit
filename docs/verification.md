# Verification record

## Files

The review CSV has 64,877 data rows, including the GUIDE row. It carries actual file contents. Decoding the rows independently produced the same 348 paths as the original supplement. The two packages each passed their own 347-entry manifest. All 106 Python sources, including those inside archives, were unchanged. The three PNGs in the guide match A033, C068 and D034 byte for byte.

Of the 348 paths, 338 match the original supplement byte for byte. The differences comprise R001–R003 (review notice, guide and manifest), three PDFs with creation dates removed, and four repacked ZIPs (A002, D066–D068). The four ZIPs retain the original member lists. Changes involve diagnostic paths, manifests and one gzip header. The decompressed timestamp table is unchanged. All eight review ZIPs passed their internal artifact manifests. The original identifying ZIP is excluded. The [archive comparison](archive-comparison.csv) records the file-level checks, including nested entries. Digests are evidence of consistency, without proof of chronology or authorship.

## Checks run during packaging

- macOS arm64, Python 3.12.5, NumPy 2.1.3, pandas 2.2.3, SciPy 1.14.1 and Matplotlib 3.9.2. This differs from the historical Linux environment. No new dependency installation or download of raw traces was used for these tests.
- Primary offline verification passed 59,204 checks on derived records. S25 output matched its reference. Nine synthetic rule examples, their arm swaps and 2,025 interval pairs passed.
- [Selected value checks](../scripts/check_results.py) compare saved outputs with numbers transcribed from the draft and supplement. Coverage includes counts in Tables 3–9, selected rows and measures in Tables 13–16, and values behind three images. This does not establish every claim, method or reference.
- Appendix F verified 13 tables within tolerance and all 25 input hashes exactly. A separate export agreed byte for byte on 12 CSVs and the input digest list. The other CSV, performance.csv, differed in 11 cells confined to service_lower and service_upper. The largest absolute difference was about 8 × 10⁻¹¹, below 10⁻⁹. The repository retains the supplied file.
- Figures 2 through 6 were redrawn as PNG and PDF in scratch space. This checks that the scripts run. It does not certify visual or byte identity. Figure 1 requires an external case.
- The archived Linux log reports seven score differences across 14 conditions and no target-rank changes. The log ends with exit code 0. The separately reported Debian run lacks a log. Neither run was repeated here.

## Limits

No new raw rescoring, network retrieval, wall-time probe, live collection, external dependency audit or human replication was performed. The complete per-metric checkpoints, third-party raw traces and wheels are absent. Some source hashes refer to files that must be obtained independently. The primary package's private archive index is historical metadata. Its listed archives are not bundled.

Original campaign scripts for common eligibility, prior readings, backfill, numerical origin, RE1, fault-time sensitivity and secondary probes are incomplete or absent. E provides replacement analyses for the stated comparisons, with only EASE covered among F1 probes. Some other results are summaries. Repeated phases, cutoffs and transformations use the same incidents.

The root and embedded artifact manifests apply to this distribution. Some historical checksums intentionally refer to prior versions. E037 records three hashes of PLAN_RERUNS.md, of which only the final one matches the current copy. S23 PRE_EXTENSION records an earlier state. Do not refresh those records to make historical checks pass.
