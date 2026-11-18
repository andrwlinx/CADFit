# Held-out pipeline evaluation protocol (fresh2) — frozen before any fresh2 outcome is seen

Submission: bench/h2_submit.sh (freezes every arm, then submits). Status: proposed for reviewer approval (run run_20261026_b59bde60, round 3). No fresh2 reconstruction,
score or timing has been produced or inspected. The 300 STLs are on disk (needed to run); nothing derived
from them beyond the manifest checks in review round 1 (count, split balance, disjointness) and the
watertightness check in round 2 (26 of 300 GTs are open) has been looked at.

## Cohort
- bench/cadbench/fresh2: 300 parts, 150 benchA-hard + 150 benchE-hard (CADBench), disjoint from every other
  set on disk (review round 1 verified, including by source-part prefix).
- Every part is in every denominator. A part an arm leaves without a model scores 0 (validity-gated).

## Source freeze
- One commit C (the commit that adds this file and bench/h2_submit.sh). Every arm runs from a full
  `git archive` of its source (bench/ replay and judge code included), created before submission:
  - d0: `git archive e260397` + bench/d0_infra.patch (infrastructure only: decimation memory bound, CadQuery
    worker retry; same as dev5 d0) + bench/d0_seed.patch (common experimental control: revolve-axis surface
    sampling seeded by CADFIT_SEED, as in every other arm; e260397's sampler ignored the seed). No method change.
  - dx, v2, v3: `git archive C`.
- The runner (bench/run_parallel_arms.sh: arm flags, environment) runs from the frozen tree too
  (RUNNER_SRC=bench/runs/h2_src, set by bench/h2_submit.sh); job scripts are copied by sbatch at submission.
- Every post-processing step runs from the frozen tree `bench/runs/h2_src` = `git archive C`, by
  bench/h2_post.sh, in this order: score (bench/score.py --cad, robust judge as of f708bb2) → trim on each
  v3 run (bench/analysis/trim_posthoc.py = exec_verify trim stage; records the selected program/STL) →
  section (bench/section_control.py) → rejudge (bench/rejudge.py, on the delivered artifacts including the
  selected trim variants) → surface (bench/detail_scores.py, fused-boundary definition, selected trim
  artifacts via --trim) → timing (bench/analysis/timing_export.py) → stats (bench/analysis/v2_dev.py with
  --manifest fresh2: refuses to analyse a run lacking a record for any of the 300 parts).

## Arms (bench/run_parallel_arms.sh flags at C)
| Arm | Definition | Runs |
|---|---|---|
| d0 | pre-v2 beamsec pipeline (+ infra and seeding-control patches) | SEED 0 |
| dx | d0 flags + execution-verified delivery (exec-verify) | SEED 0 |
| v2 | dx + original-mesh sections/scoring + shared geometry fixes | SEED 0, 1, 2 |
| v3 | v2 + precise extents (part-extent sweep, finer grid on thin directions, ends snapped to cap planes, grid-end alternative kept) | SEED 0, 1, 2 |
| v3+trim | each v3 run's delivered program + silhouette-trim variant (exec_verify trim stage, post hoc on the saved deliveries; its added time measured) | derived from each v3 run |
| section-only | best whole-part section extrusion, executed and validity-checked (bench/section_control.py) | deterministic |

Rationale for repeats: dx−d0 and v2−d0 are large (dev: +0.10/+0.11); v3−v2 and trim are small (dev:
+0.009, +0.005) and need repeats. d0 and dx are single-run references: v2−dx compares a 3-run part mean with
one dx run, which is unbiased but is not a matched-seed replicated contrast. For repeated arms both per-run
validity rates and "valid in every repeat" are reported.

## Resources and retry policy (identical for every arm)
- Slurm job: 48 CPUs, 180 GB, 12 chunks of 25 parts per run (bench/h2_submit.sh), JOBS=3 parts at a time per job (CADFIT_MAX_PARALLEL=3,
  inner workers ~nproc/3); partitions mit_normal + mit_preemptable with requeue (parts are resumable:
  a part with final_iou.json is skipped; a requeued part restarts from scratch); preemptable nodes
  node1700–1705, 1708–1709, 1800–1805 excluded (node1701 and node1801 observed without /orcd/software; the
  list is exactly bench/h2_submit.sh's EXCL). Infrastructure amendment after launch (2026-11-01 17:30): the
  failing nodes are those tagged `ubuntu24` (node2801 also), so jobs require `--constraint=rocky8`; two
  h2s1 chunks (4, 5) had exited at start on node2801 without running any part and were resubmitted with the
  constraint (job 27590010). No part had started; no method or analysis change.
- A chunk that is OOM-killed is rerun once with JOBS=2; a part still without a model after that scores 0.
  The same rule applies to every arm. Number of reruns and of parts affected is reported per arm.
- Timing (bench/analysis/timing_export.py, keyed by run and part): successful-attempt wall time
  (final_iou.json duration), number of attempts (job logs; retried attempts' time is not in it), the
  concurrency of the delivering job, and the trim stage's seconds. Reported as successful-attempt deployment
  latency under this configuration, not total compute and not an algorithmic speed comparison.

## Metrics
- Primary: validity-gated CAD IoU (score.py --cad: program replayed in a fresh process, OCC validity of the
  shape and every solid, judged by robust_iou), mean over all 300 parts.
- Also reported: valid deliveries, failure types (no model / does not build / invalid), mesh IoU, the two
  splits separately and their balanced average.
- Surface agreement (diagnostic, secondary): recall/precision/F at tau 0.25/0.5/1/2% of part size against the
  fused occupied boundary, exact distances, gated; common-valid subsets reported as diagnostic only.
- Small differences (|mean diff| < 0.01) are re-checked with bench/rejudge.py: every part judged by the
  Monte Carlo estimate is judged again on the same executed STL with an independent seed and 4x the union
  samples (exact-judged parts have no sampling error); selection decisions fixed.

## Contrasts and statistics (prespecified)
- Primary contrast: dx − d0 (reliability of execution-verified delivery), analysed alone.
- Secondary confirmatory family (exactly these four): v2 − dx, v3 − v2, (v3+trim) − v3, (v3+trim) −
  section-only. Other comparisons with section-only are descriptive.
- Repeats are averaged within part before comparison (v2, v3, v3+trim: mean of 3 runs per part). Parts are the
  resampling unit; bootstrap within split (10,000 resamples, seed 0), reporting the balanced-split mean
  difference and its 95% percentile interval (nominal). Two-sided paired sign tests with Holm correction over
  the 4 secondary contrasts; the Holm correction applies to the sign tests, not to the intervals.
- Validity changes reported as paired counts (valid in a / valid in b).
- No part-level selection of best runs. No exclusion after the fact.

## Reserved before any fresh2 outcome (GPU studies, run later)
- bench/cadbench/fresh2_subset.json (bench/fresh2_subset.py): 20 benchA + 20 benchE parts drawn from the
  manifest alone with random.Random(20261101). The LLM agent study on fresh2 (corrected harness: code,
  code+section, skills, matched scripted policy; Gemma-4-31B; 3 episodes per condition, clustered by part)
  and the CADFather comparison (common judge, bench/cadfather_adapt.py) use exactly these 40 parts.
- Opus/Sonnet — deferred by the user; if added, on the same 40 parts.

## Measurement notes
- Surface agreement uses the OCC-fused boundary; a part whose solids do not fuse uses the winding-number
  approximation and is flagged (`boundary: winding`) in the output and reported as such.

## Amendments after outcomes existed (2026-11-05)
- **Replay-failure recovery (post-outcome measurement amendment to frozen generation; dated 2026-11-05,
  decided after the affected score files existed, so not preregistered).** The per-part score cache
  (h2_src_c) stored replay failures that were never a usable evaluation: h2s0_dx 299/300 "ns_sandbox:
  could not make read-only" (sandbox setup on one node), h2s2_v2 222 "timeout 900s" (seeds 0/1 of v2 had
  none), h2s0_d0 7 rc -9 kills + 3 timeouts. Classes (`score.env_failure`): *setup* = the sandbox could
  not be set up (no evaluation took place); *resource* = rc -9 kill or the 900 s timeout, which may be
  the machine or the program and is called a resource-limit failure, not a proven machine fault.
  Rule, identical for all 8 runs: the eligible list is frozen from the original score files
  (kept as h2_scores_<run>.pre_recovery.json; list in bench/runs/h2_env_cleared.json); each listed part
  gets **one** recovery scoring pass from h2_src_c3 (= h2_src_c2 + this rule) with the same judge, the
  same 900 s limit and the scorer's existing single retry of a silent replay death, at fixed
  concurrency JOBS=4 on mit_preemptable rocky8 nodes; the recovery result is cached and terminal
  (h2_env_clear.py refuses a second pass). A recovery that fails again scores 0 in the gated metric,
  and its cause is reported separately from geometric invalidity. Programs are not regenerated and no
  search or selection is redone. Both the original and the recovered analyses are reported, whatever
  their significance.
- **Trim records not recovered.** The trim run's own replay failures stay as frozen (e.g. seed 0
  00403399: valid v3 delivery 0.9307, trim record "timeout 600s", scored 0). The final-package-vs-v3
  contrast is reported as preregistered, with a diagnostic split into the second fuse/repair pass
  (`gated_no_trim`) and the trim proper, and the full added wall time.
- **Closed models.** Claude Opus 5.5 and Sonnet 5.5 ran on the 40 reserved parts (three independent
  episodes per part, code and skills toolsets, effort high, same budget; every delivered program re-judged
  by score.py's CAD replay, repeats averaged within part); exploratory, compared per part with the pipeline
  in bench/analysis/closed_vs_pipeline.py. A first Opus run on node4002 (every executed call timed out
  at 90 s) was set aside as agentsk_f2/opus55_node4002_failed and rerun; bench/claude_job.sh now builds
  one CadQuery box before any API call.
- **Execution log of the recovery pass (2026-11-05).** h2s0_d0 (job 28015490) completed its pass at 17:19
  from the pre-rule c3 code; its 10 eligible parts failed again (13 OOM kills in the job) and stay 0 —
  terminal. Its ORCD ".pre_recovery" copy was made after that rewrite and is renamed
  `.recovered_copy.json`; the originals are in results/heldout_pre_recovery/. h2s0_dx's first recovery
  job (28015491) was scheduled on node4002, the node whose replays timed out in the discarded Opus run;
  it was cancelled before writing its score file (completed evaluations it cached stand; failures were
  not cached by that code) and resubmitted excluding node4002 (28032524). Same single pass.
- **Per-part caches for section control and rejudge (2026-11-08; I/O only).** The section-only job ran
  into the 12 h limit on mit_normal and lost its work (no per-part results); section_control.py and
  rejudge.py now cache each part's result, as score.py and trim_posthoc.py already do. Values are
  unchanged. The section step is resubmitted on mit_preemptable (2-day limit) from h2_src_c3 with the
  cached script copied in (h2_src_c4 is not created; only these two I/O changes are added).
- **Common-protocol replay of trim programs (added after review, 2026-11-07; not preregistered).**
  bench/trim_common_replay.py replays each seed's delivered trim program with score.py (900 s, sandbox,
  per-solid validity). Seed 2's first run (node3005) hit 32 sandbox-setup failures (stderr listing
  another job's /tmp/.../mounts; the 300-character tail had cut the "ns_sandbox" marker, so they were
  cached as build errors). score.py now keeps both ends of stderr and classifies these as setup; the
  32 cached records were removed and seed 2 rerun excluding node3005 (job 28626177). Seed 0 timed out at
  2 days and was resubmitted (replay records cached). The rejudge job (28032513) started before its
  per-part cache existed; if it times out, rejudge2 (28619447, afternotok) reruns it with the cache and
  stats2 (28619448) follows.
- **2026-11-13.** A cluster event cancelled surface (28619445), trimcommon0 (28619446) and rejudge2
  (28619447) at 2026-11-11 08:12:56 (and with them stats2). Per-part caches kept their progress (rejudge
  1,188 records). Resubmitted: surface 28918331, trimcommon0 28918332, rejudge3 28918333, stats3 28918334.
  Common-protocol trim replay: seed 1 0.9478 (300 valid) and seed 2 0.9458 (299 valid), equal to the
  trim stage's own records for those seeds.
- **2026-11-16.** trimcommon0 (28918332) completed 2026-11-14: seed 0 0.9415 (299 valid), equal to the
  trim stage's own record; mean over seeds 0.945, equal to the trim arm. rejudge3 (28918333) completed
  2026-11-14 with 0 errors on all 11 arm-runs (h2_rejudge.json); stats3 (28918334) wrote
  h2_primary_rejudged.json and h2_secondary_rejudged.json from the frozen tree h2_src_c3. Against the
  original judge, no arm mean moves by more than 0.0002 and no contrast by more than 0.0001; all five
  contrasts keep sign and significance (v3 − v2 +0.0063 → +0.0062, CI lower bound +0.0004). The stats3
  run also regenerated h2_primary.json / h2_secondary.json, identical to the committed *_local copies.
  surface (28918331) hit its 2-day limit 2026-11-15 after ~1,715 of 3,300 part scores (seed 0 all arms,
  h2s1_v2, part of h2s1_v3; detail_scores.py caches each part). Resubmitted unchanged as 29360556 with
  the time limit cut to 8 h to fit before the 2026-11-17 monthly maintenance; a further 2-day run
  follows after maintenance.

## Amendment 2026-11-17: released-CADFit arms (added after outcomes of the other arms existed; frozen before any released-arm outcome)
Motivation: two independent reviews (rounds 3 and 4) asked whether the delivery failures of d0 belong to
the released method or to our modified configuration. No fresh2 outcome of these arms exists when this is
committed; the outcomes of every other arm on fresh2 are known, so these arms are labelled as an amendment,
not as preregistered.
- **rel**: released CADFit, upstream `origin/main` at fb31f63 (2026-06-17), full tree, with exactly the two
  infrastructure patches d0 carries (bench/rel_infra.patch: d0_infra.patch's run_pipeline.py hunks — decimation
  memory bound — rebased onto fb31f63, identical changes at a 153-line offset; the cq_worker.py part does
  not apply because the released tree has no cq_worker.py; bench/d0_seed.patch: revolve-axis surface sampling
  seeded by CADFIT_SEED). Flags: `--max-iterations 1 --keep-history` (released defaults otherwise; the
  released CLI has no --seed, so CADFIT_SEED=0 is set in the environment). --keep-history only disables the
  final cleanup, so the intermediate programs survive for relx; the search is unchanged.
- **relx**: arm dx's execution-verified delivery applied post hoc to each rel part (bench/released_deliver.py,
  mirroring run_pipeline.py's --exec-verify block): the final program, its fused rewrite, the search program
  and the three best single non-cut candidates are executed in fresh processes and judged against the input
  STL; the best OCC-valid one is delivered, invalid solids repaired when none is valid. exec_verify is
  imported from arm dx's frozen tree (bench/runs/h2s0_dx_code), so the delivery code is dx's. After relx,
  rel's history is pruned to the final model, candidate scripts and evaluated_operations.json.
- Seed 0 only (as d0 and dx). Same cohort (300 fresh2 parts), resources, chunking, node constraints,
  requeue and OOM rule as every other arm; JOBS=3.
- Scoring: bench/score.py --cad (900 s replay, per-solid validity, robust judge as of f708bb2) on h2s0_rel
  and h2s0_relx, from a new frozen tree bench/runs/h2rel_src (git archive of the commit adding this
  amendment). The 2026-11-05 replay-failure recovery rule applies unchanged (one terminal recovery pass for
  setup and resource failures, same classes, same judge).
- Contrasts (paired over parts, bootstrap within split 10,000 resamples seed 0, exact two-sided sign test
  at +-0.005): **relx − rel** (does execution-verified delivery fix the released method's deliveries; the
  amendment's primary contrast) and **rel − d0** (descriptive: released vs our configuration). Validity
  classes (valid / built-invalid / build error / missing / resource / setup) reported for rel and relx.
  No other comparison is added; no Holm family is extended (the amendment is reported separately).
- **2026-11-17.** Released arms submitted from commit 4ad6ba1 (frozen trees h2s0_rel_code = fb31f63 +
  rel_infra.patch + d0_seed.patch, runner h2rel_src): job 29477528 (12 chunks). A first submission attempt
  stopped before submitting because git apply rejected d0_infra.patch on the released tree (153-line
  offset, one context line different); the unpatched frozen tree was deleted and the hunks were committed
  rebased as bench/rel_infra.patch (identical changes). Surface: job 29360556 (8 h) and 29397382 stalled on
  h2s1_v3/00420124 — its fused boundary timed out (1800 s, recorded) and the winding-number fallback
  ran >8 h single-threaded with JOBS=1, blocking every later part (2,265 of 3,300 cached). 29397382 was
  cancelled and the step resubmitted with JOBS=4 (job 29477571; parallelism only, per-part values and seeds
  unchanged), so the slow part no longer blocks the rest.
