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
