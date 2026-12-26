# Reruns and new measurements, 25 December 2026

Fixed before any output of parts F2 to F5 was computed. Part F1's 15 s repeats were still running and most of their rows had
been seen. Code and runs by Claude Opus 5.6 at the author's request. The traces were already used in the paper, so nothing here
adds incidents. All outcomes are reported, including failures and timeouts.

F1 Graph methods. Repeat the archived ICA-LiNGAM (48 calls) and CIRCA (24 calls) scripts unchanged at the 15 s cap.
F2 Longer cap. Every call that hit 15 s in the archive or in F1 is run again with a 300 s cap, all else unchanged. Report status,
   root rank and wall time. A call that still times out stays a timeout. Up to three calls run at once.
F3 BARO end-to-end probe. Repeat the archived 18 conditions with the archived script and pinned source revision.
F4 EASE metric-only adapter. The archived adapter is not in Online Resource 1. Rebuild it from its feasibility note and patch, call the
   authors' `ease` function unchanged at the pinned commit, and compare all 672 root ranks (84 cases, 4 schedules, 2 horizons) with
   the archived ranks. Every mismatch is reported.
F5 Receiver-limited transport. Section 7.1 asks for queue delay and drops at the actual capacity limit and for target-level offsets.
   New loopback measurement with real processes and real HTTP requests; metric values replayed from public RE2 traces.
   - Cases: first DISK case per system in the archived plan. Window: first 96 native seconds (six 16 s blocks), real time.
   - Schedules, same keys per block: key stagger, target stagger (SHA-256 offset of the service name, rotation 0, as in Appendix E),
     synchronized burst at phase 1.
   - Path: one endpoint process serves values. A collector sends one GET per target that has due keys in a second, then one POST with
     that second's records to a receiver. The receiver admits each record to a bounded FIFO queue. One worker serves records at a
     fixed configured rate.
   - Receiver rate: 1.25, 4 and 20 times the case's mean offered records per second. Queue limit: 64 records, or 100,000 (no drops expected).
   - Three repetitions, order shuffled with seed 20261225. Up to 18 runs at once on a four-core container, with no other job running.
     (Changed from nine before any run of this part, to halve the elapsed time.)
   - Report per run: requests, application bytes on both hops, peak arrivals per second, drops, queue depth, queue delay
     (median, 95th percentile, maximum), missed one-second deadlines, CPU time of the collector and receiver processes.
   The service rate and queue limit are settings, not properties of a product. CPU is descriptive because runs share cores.
   These runs are a separate experiment. They are not pooled with, or a repeat of, the archived transport and live measurements.
Not attempted: LLM-inference, RE3, FSE and AnoMod probes and the two live pilots, whose scripts are not archived. The LLM raw archive is a Git LFS
object that this environment cannot fetch.

## Addendum, fixed after F1 to F4 were seen and before F5 and F6 were computed
With the 300 s cap, all 12 ICA-LiNGAM TrainTicket calls returned ranks. CIRCA returned ranks for three staggered inputs and raised a
singular-matrix error for the other three staggered and all six synchronized inputs. Six cases cannot support a rate, so:
F6 CIRCA on all 90 DISK/SOCKET cases, canonical input, stagger and burst phase 1, plus full acquisition as a control. Archived `launch` code,
   300 s cap, seed and matrix construction unchanged. No-zero input is not run, because the graph step rejects missing values.
   Report valid ranks, singular errors, timeouts and top-one counts by schedule and system, each case against its archived or Appendix E
   correlation-matrix rank status, and paired results only where both schedules return a rank. This is a post hoc extension.
   The archived plan's gate for a 90-case run (all six cases valid in every arm) was not met; this run departs from it on purpose.
   Because a failure is not a wrong rank, no accuracy comparison is made over all 90 cases.
