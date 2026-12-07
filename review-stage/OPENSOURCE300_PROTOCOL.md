# Open-weight agents on the 300-part cohort: protocol (2026-11-19, before any episode)

## Why
Advisor meeting 2026-11-19 asked for the open-source models on the full held-out cohort
(earlier open-weight results covered 20 development parts with the older tools only).

## Question
On all 300 fresh2 parts, do the CADFit tools (revised package, v3) change what open-weight
agents deliver compared with plain code under the same checking, and at what time cost?

## Cohort
`bench/cadbench/fresh2`: all 300 parts (150 benchA + 150 benchE), the optimizer study's
held-out cohort. The optimizer's outcomes on these parts were seen before this protocol;
no open-weight agent has run on 260 of them. 40 (`fresh2_subset.json`) were used by the
earlier agent study.

## Conditions
6 models x 2 toolsets, one episode per part (3,600 episodes):
- models (`bench/agentsk_models.py` in the frozen tree, model-card sampling, thinking on where
  the model has it): gemma4-31b, qwen36-35b-a3b, qwen38-27b, gptoss-120b, gptoss-20b,
  devstral2-24b;
- toolsets: `code` and `skills`;
- tools: the frozen v3 tree `bench/runs/tv_v3_src` (git archive 92ab47a), the tree of the
  tools-v3 study, so the check cap and delivery rule are that study's;
- budget as in every agent study: 40 calls, 30 minutes, max tokens 16,384, last 6 tool results
  kept, CADFIT_AGENT_EXEC=1; vLLM on one H200 per job, 8 episodes at once.

## Endpoint and analysis
Validity-gated IoU of the delivered program, scored offline with score.py's CAD replay
(bench/agentsk_score.py from the frozen tree); a missing delivery scores 0 and stays in the
denominator.
- Primary (per model): skills - code. Paired split-stratified bootstrap over parts (10,000
  resamples, seed 0), exact sign test at +-1e-9, Holm over the six models.
- Secondary, descriptive: mean and median minutes per part per cell, tool vs model time,
  delivery and validity classes, and each cell next to the optimizer v3 (h2s0_v3) on the same
  parts.
- Descriptive, not an outcome test: time and score against input complexity
  (`results/heldout/part_complexity.json`: B-rep faces, surface types, mesh size).

## Stopping and reruns
One run of every cell; no extra episodes after outcomes are seen. An episode ended by
infrastructure (model server crash, node failure, preemption, job time limit) rather than by a
model decision or the episode budget has no result.json and is rerun by resubmitting the same
job (agentsk_run.py skips finished episodes); every resubmission is logged below.

## Execution log
- 2026-11-19 18:35 EST: submitted from 1a46824 (bash bench/os300_submit.sh), 30 jobs (6 models x 5 chunks
  of 60 parts), H200 on mit_normal_gpu (per-user cap 2 GPUs). Weights already in the pool's HF cache.
- 2026-11-24: 24 jobs completed; 6 hit the 6 h job limit (gemma4-31b c0 c1 c2 c4, qwen38-27b c1 c4), leaving
  48 gemma and 9 qwen38 episodes without result.json. Rerun rule: the same command resubmitted for exactly
  those chunks (30378357-30378363, names *_c<k>r). Smoke test 29699679 (A100, dev part, tag os300_smoke)
  completed and is not part of the study.
- 2026-11-24: scoring of the four complete models (devstral2-24b gptoss-120b gptoss-20b qwen36-35b-a3b,
  code+skills) submitted as 30378508: frozen-tree agentsk_score.py run from tv_v3_src (its bench/runs/os300
  is a symlink to the live run dir), parts file bench/runs/os300/parts300.json (fresh2 manifest, 150/150),
  -> bench/runs/os300_scores_a.json. Gemma and qwen38 are scored after their reruns finish.

## Amendment 2026-11-27: replay-failure recovery (post-outcome; not preregistered)
Decided after os300_scores_a.json existed. In that first scoring pass (job 30378508, node1629) most CAD
replays of two cells never produced a usable evaluation: devstral2-24b code 284/300 and skills 294/300
(and gptoss-120b code 16) crashed while setting up the replay sandbox, with another user's job mounts in
the error ("replay crashed ... /mounts/"); gptoss-20b skills hit the 900 s replay limit on 271/300.
Rule, the held-out study's (HELDOUT_PROTOCOL.md amendment 2026-11-05) applied unchanged to every cell of
both score files (a: devstral2-24b gptoss-120b gptoss-20b qwen36-35b-a3b; b: gemma4-31b qwen38-27b, whose
pass had not started when this was written): the eligible list is frozen from the first-pass score file
by score.env_failure ('setup' = sandbox setup failed, including leaked mounts; 'resource' = rc -9 or the
900 s timeout); bench/os300_env_clear.py keeps the original as <scores>.pre_recovery.json, removes those
episodes' cached replay records and logs them in bench/runs/os300/env_cleared.json; one recovery scoring
pass with the same frozen scorer, judge and 900 s limit, at JOBS=4 on mit_preemptable rocky8 excluding
node1629; the recovery result is terminal (a second pass is refused). A recovery that fails again scores 0,
and its cause is reported separately from geometric invalidity. Episodes are not rerun. Both the original
and the recovered analyses are reported; the recovered one is primary because the original measured the
scoring machine, not the models, for the cells above. 'resource' failures may reflect the program (a
replay that is genuinely too slow), not the machine; that class is reported as a resource-limit failure.

## Amendment 2026-11-29: parallel winding-number evaluation (computation only; values bit-identical)
Both scoring passes stalled on one part, fresh2 00979463 (6.0M-triangle GT mesh, not watertight): the
frozen judge labels the GT by a serial numpy generalized winding number, ~19 h per judge, and a cleared
episode needs two (mesh and CAD). Jobs 30759971 (recovery a, requeued once by preemption) and 30759498
(first pass b) had every other episode cached and only that part running; both were cancelled. The
frozen tree is copied to bench/runs/tv_v3_src_p and bench/gwn_parallel_patch.py replaces score._gwn with
a version that, when CADFIT_GWN_PROCS > 1 and the mesh has > 1e6 triangles, evaluates the same chunks
with the same numpy expression in forked workers. Verified bit-identical (np.array_equal) to the frozen
function on a 1.18M-triangle open mesh for one-point and seven-point chunks, and identical on the serial
path. Nothing else in the tree differs. Scoring resumes from the per-episode caches with that tree;
worker count and parallelism do not change any value (seeded per part).

## Execution log (continued)
- 2026-11-29: first pass b (job 30993884, gemma4-31b qwen38-27b, tree tv_v3_src_p) completed 23:20 ->
  bench/runs/os300_scores_b.json. Recovery rule applied to it (os300_env_clear.py): 1 episode eligible
  (qwen38-27b code, resource); original kept as os300_scores_b.pre_recovery.json; recovery pass job 31032634
  completed 23:57. Recovery pass a (job 30993883, the four other models) completed 2026-11-30 15:44 ->
  bench/runs/os300_scores_a.json (original kept as os300_scores_a.pre_recovery.json). Every cell has 300
  records; after recovery 1 replay failure remains (gptoss-20b code), scored 0.
- 2026-11-30: primary analysis, bench/analysis/os300_primary.py (v2_dev.py's split-stratified bootstrap and
  sign test, ties at +-1e-9, Holm over six models) -> results/os300/os300_primary.json (recovered, primary)
  and os300_primary_pre_recovery.json (original records). Recovered: skills - code is positive for all six
  models, Holm p <= 1.5e-15 for each. Original records: devstral2-24b is not significant (its replays did not
  run) and gptoss-20b is negative (271 skills replays at the 900 s limit), the other four as recovered.
- Decided 2026-11-30 (after outcomes; authors' go-ahead): gptoss-20b episodes that ended on a vLLM HTTP 500
  (the harmony response parser rejecting the model's own output; 55 code, 100 skills) count as ended by the
  model, not by infrastructure: the server was up and answering, the episode has a result.json, and the
  error follows the model's malformed output. They are scored as delivered and not rerun. Sensitivity
  (bench/analysis/os300_summary.py -> results/os300/os300_summary.json): without the 136 parts where either
  gptoss-20b episode ended this way, skills - code is +0.516 [+0.462, +0.569] on 164 parts (155/6), against
  +0.412 on all 300. Reported in the paper (Section 7, Appendix).
