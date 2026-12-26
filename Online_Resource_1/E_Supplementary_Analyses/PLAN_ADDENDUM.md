# Addendum, fixed after parts A2 to A4 and B1 to B3 were seen and before parts B4 and B5 were computed

B4 Uniform scale floor. B2 showed that replacing only the mean leaves the canonical contrast unchanged. This asks whether a floor
   applied equally to both schedules, scale' = max(scale, f x |mean|), removes the contrast. Grid f = 0, 0.01, 0.03, 0.1, 0.3, 1, all reported.
   Applied to canonical, no-zero and dense-normal calibration, on the matched pairs and catalogs of B1. No value of f is recommended.
B5 Target-level stagger. Prometheus offsets whole targets, not single metric keys. Keep the same keys in every 16-step block as the
   key-level schedules, but read all selected keys of one service at one offset: (SHA-256 of the service name + r) mod 16, r = 0..15.
   Compare each rotation with burst phase r under canonical, no-zero and dense-normal calibration on the common catalog of the pair.
   Report the per-step peak of planned keys. A service prefix stands for a scrape target. This is offline replay with no
   network, queue or cost measurement.
Suites, horizon, ranker, eligibility rules and resampling are those of B1. All results are reported.
