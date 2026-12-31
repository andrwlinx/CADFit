# abc0000: IoU + one-sided Hausdorff, hardest parts (Ghadi, 2026-12-10)

Set: the lab's `0000.zip` (300 raw ABC meshes, `bench/drive/abc0000`).
Pipeline: arm `v3`, seed 0, code snapshot `git archive 1a46824`, run on ORCD
(`/orcd/scratch/orcd/010/a_lin/cadfit_a0k`, `bench/arms_job.sh bench/drive/abc0000 a0k 12 v3`).
Judge: `bench/score.py --judge soup --cad` (`bench/a0k_score.sh`, `bench/a0k_score_part.sh` per subset).

`hd_in_cad`: max distance from 50k samples on the input surface to the delivered CAD, in the
normalized frame (largest extent spans [-1, 1]); `hd_in_cad_p99` is the 99th percentile,
`hd_in_cad_at` where the max is. IoU column = `iou_cad_gated` (0 if the CAD does not build or is not OCC-valid).

Files: `a0k_scores.json` (raw per-part scores, all 300), `ranking.json` (one row per distinct
shape, 270 after removing exact duplicates), `diag/` (input coloured by distance to the CAD,
made with `bench/analysis/a0k_detail_diag.py`).

## Summary
- 300 parts, 270 distinct shapes. Mean gated IoU 0.683, median hd_in p99 0.083.
- No model: 00000023, 00000218, 00000227, 00001620. Did not finish in 30 h: 00000857.
- Invalid CAD: 00000221, 00000300, 00000305, 00000380, 00000992, 00001435, 00001665, 00001676.

## Hard set
**A. Large regions missing** (worst hd_in p99): 00002152 (IoU 0.42, hd 1.99), 00001648 (0.44, 1.79),
00002253 (0.35, 1.70), 00001122/00001123/00001576 (0.47, 1.36), 00000281 (0.36, 1.21),
00001125 (0.47, 1.44), 00000381 (0.40, 1.09), 00000648 (0.83, 1.07), 00001137 (0.53, 0.97).

**B. High IoU, detail lost** (IoU >= 0.85, largest p99):
| part | IoU | hd_in | p99 | what the CAD misses (diag/) |
|---|---|---|---|---|
| 00001152 | 0.88 | 0.73 | 0.61 | long thin shaft + end piece; gear teeth smoothed |
| 00002322 | 0.90 | 0.77 | 0.57 | small detached piece and thin link beside two perforated plates |
| 00002046 | 0.90 | 0.59 | 0.52 | all 6 connector pins |
| 00001950 | 0.88 | 0.57 | 0.51 | coarse everywhere (single extrusion): top recess, stepped edges |
| 00000607 | 0.99 | 0.67 | 0.43 | thin bent strip beside the plate |
| 00002361 | 0.90 | 0.59 | 0.31 | long thin bar along the bottom front edge |
| 00000433 | 0.94 | 0.34 | 0.25 | thin angled clip on the back face |
| 00000756 | 0.98 | 0.29 | 0.22 | stub on the bottom, part of a side boss |

**C. Pipeline failures**: the 5 parts above with no model / no finish.

Pattern in B: the greedy selection keeps operations by IoU gain (`greedy_iou_based_pruning`,
candidates under IoU 0.0005 dropped in `greedy_search.py`), so thin or small features that hold
<1% of the volume are never kept. Open question for Ghadi: some missed pieces are detached
from the main body (00000607, 00002322); raw ABC meshes sometimes carry stray pieces.

## Fixes (2026-12-23)
Two fixes for the detail loss in B, scored the same way (`fix_comparison.txt`, made by
`bench/analysis/a0k_fix_compare.py`). Parts a fix did not produce fall back to v3.

**Fix 1, detail recovery** (`detail_recovery.py`, post-processing, no pipeline rerun). Samples the
input surface, finds connected regions farther than 0.03 from the CAD, fits each with a
convex-hull prism (added if the region is outside the CAD, cut if inside), and keeps a prism only if
the program still builds valid, p99 drops and IoU stays within 0.003. ORCD:
`bench/detail_recovery_batch.sh` (10 parts per array task, 24 GB; 96 GB for the retries).
- All 296 scored parts: mean gated IoU 0.690 -> 0.702, median hd_in 0.141 -> 0.118, median p99
  0.084 -> 0.066; p99 better on 60, worse on none. One IoU drop > 0.01 (00001147, gated 0.819 -> 0.769,
  program unchanged: a judge artifact, see the judge caveat below). 25 fall back to v3 (11 failed even at 96 GB; 14 were
  skipped because v3 saved their program as `best_greedy_parallel.py`).

**Fix 2, coverage-aware greedy** (`coverage_pass` in `cadquery_ops.py`, opt-in with
`CADFIT_COVERAGE_GREEDY=1`, arm `v3cov`). After the greedy and its backward pass, adds unused
candidates (including those under the 1e-2 IoU filter) ranked by missed input points covered x
precision, if p99 drops >= 5% and IoU stays within 0.003. Needs a pipeline rerun; run on the 142 parts
in `fix2_rerun_parts.txt` (v3 p99 > 0.1 plus a 16-part test set).
- 142 parts: median p99 0.219 -> 0.146 (fix 1 on the same parts: 0.167), better on 60; but worse on 7
  and IoU down > 0.01 on 16, 3 of them invalid CAD (00000254, 00001478, 00001948). Part of that is
  run-to-run variance of the pipeline, but it stays opt-in.
- Known gap: a missed point counts as covered when a candidate surface is near it, even if the
  point is inside the current model (overfill, which an addition cannot fix). On 00002046 every try
  was such a candidate.

Group B (p99 / gated IoU; f2+f1 = fix 1 applied to the first fix-2 test run):
| part | v3 | fix 1 | fix 2 | f2+f1 |
|---|---|---|---|---|
| 00000433 | 0.252 / 0.937 | 0.029 / 0.955 | 0.204 / 0.938 | 0.039 / 0.950 |
| 00000607 | 0.434 / 0.994 | 0.434 / 0.994 | 0.434 / 0.994 | 0.434 / 0.994 |
| 00000756 | 0.218 / 0.977 | 0.065 / 0.983 | 0.071 / 0.981 | 0.036 / 0.985 |
| 00001152 | 0.613 / 0.880 | 0.202 / 0.886 | 0.069 / 0.888 | 0.074 / 0.890 |
| 00001950 | 0.514 / 0.877 | 0.436 / 0.890 | 0.377 / 0.910 | 0.131 / 0 (invalid) |
| 00002046 | 0.524 / 0.900 | 0.148 / 0.913 | 0.524 / 0.900 | 0.148 / 0.913 |
| 00002322 | 0.565 / 0.898 | 0.114 / 0.923 | 0.189 / 0.909 | 0.114 / 0.910 |
| 00002361 | 0.311 / 0.900 | 0.029 / 0.913 | 0.042 / 0.911 | 0.029 / 0.916 |

00000607 (thin bent strip) is not fixed by either: no prism fits it. Sheet mode below fixes it.

## Update (2026-12-26)
**Fix 1 + sheet mode** (`fit_sheet` in `detail_recovery.py`). A missed piece no prism fits is split into flat
patches, each a thin slab along its own normal, checked by distance to the input surface (an open sheet
has winding number near 0). A sheet may cost up to 0.01 IoU. Rerun on 115 parts; the other parts, and 5
reruns without a result (00000253, 00000326, 00000558, 00000861, 00001442), keep their fix 1 result.
- 296 parts: mean gated IoU 0.702, median hd_in 0.118 -> 0.113, median p99 0.066 -> 0.064; p99 better
  than v3 on 71 (fix 1: 60), worse on none.
- 00000607: p99 0.434 -> 0.003, IoU 0.994 -> 0.987.
  The missed piece is a thin lattice; the slabs cover it but fill its holes, which hd_in does not see.
- 00002467 shows IoU 0.744 -> 0.621. This is a judge artifact: see below.

**Fix 2, second version**. Only missed points outside the current model count (closes the known gap), a
candidate must build as a valid CadQuery solid, and the pass has a time budget
(`CADFIT_COVERAGE_MAX_S`, 600 s). The budget was added after the main run; only the reruns of 00000390,
00000836 and 00001950 used it.
- 140 parts with scores: mean gated IoU 0.588 (v3) / 0.590 (first version) / 0.612; median p99 0.213 /
  0.144 / 0.147. The IoU gain over the first version comes entirely from
  parts whose CAD was invalid and is now valid (e.g. 00001478); on the other parts mean IoU is slightly lower.
- It did not reduce the regressions: against v3, p99 is worse on 14 (first version: 7) and IoU drops
  > 0.01 on 20 (first version: 16). In 14 of the 20 a main CAD variant has invalid or empty geometry, 1
  crashed, 1 timed out, 4 have no build error. So it stays opt-in.
- Taking the run with the better IoU per part (ties within 0.01 by p99) gives IoU 0.629, median p99
  0.144, p99 worse on 2. This needs both runs.
- 00002046 is unchanged (fix 1 handles it), and 00001950 now equals v3 (first version: p99 0.377).
- 00000836 (time budget, rerun): IoU 0.458 -> 0.686, p99 0.439 -> 0.063. No score: 00000203, 00000546.

**The 14 skipped parts** (2026-12-27). Fix 1 with sheet mode was run on the 14 parts whose v3 program is named
`best_greedy_parallel.py` (`a0k_scores_fix1_14parts.json`). p99 improves by more than 0.02 on 3 (00000455, 00001608,
00002253: 1.632 -> 0.389), IoU drops on none. They now count in both the fix 1 and the sheet rows of `fix_comparison.txt`;
the figures above are from before this run.
- 296 parts: mean gated IoU 0.703, median hd_in 0.113, median p99 0.063; p99 better than v3 on 74, worse on
  none. 11 parts still fall back to v3.

**Bug fix and rerun** (2026-12-28). When a program ends in `final_result`, the added solids went into `result` and never
reached the delivered CAD. This affected 70 parts. `detail_recovery.py` now sets `final_result` too, and those parts were
rerun with sheet mode (`a0k_scores_fix1_final_result_fix.json`). 65 have a new score. The other 5 keep their
earlier result: on 00000453 and 00001576 the rerun found nothing that helped (on 00001576 every one of the 6 fitted solids
made the CAD invalid), 00000109 and 00002383 ran out of memory (also with 300 GB), and 00000992 has no v3 CAD that builds. All figures above are
from before this rerun.
- 296 parts: mean gated IoU 0.703, median hd_in 0.111, median p99 0.061; p99 better than v3 on 88, worse on none.
- 50 parts with the largest v3 hd_in: 27 improve by more than 1% of the part size, 20 do not change. On 9 of those 20
  a solid is fitted to the farthest missing piece, but the CAD body does not survive a union: adding a tiny unrelated box far
  from the part breaks it too. 00001435 is already invalid in v3, so no piece can be accepted there.
- With the winding-number test (see below): 0.690 -> 0.704, no part drops more than 0.01.

**Judge caveat** (not changed). For watertight inputs, the Monte Carlo path of `robust_iou` tests inside/outside with
ray casting, which is wrong on some meshes (overlapping bodies can count as empty). The exact path does not
union overlapping bodies in the input, so their overlap counts twice. A result that switches between the two
paths can show a false IoU change.
- Rescored with one winding-number inside test (2026-12-27): 00001147 is 0.943 before and after (judge: 0.819 ->
  0.769), 00002467 is 0.744 before and after (judge: 0.744 -> 0.621).
- All 296 parts, final result: mean gated IoU 0.690 -> 0.703 with that test, and no part drops more than 0.01.
  The other numbers in this file use the original judge.

Files: `a0k_scores_fix1_sheet.json` (115 reruns), `a0k_scores_fix2v2_coverage.json`; both in `fix_comparison.txt`.
Parts stopped inside EXEC-VERIFY were finished with `bench/finish_exec_verify.py`.
Figures: `figures/` (scripts in the cadfitpp repo).
