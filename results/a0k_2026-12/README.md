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
  0.084 -> 0.066; p99 better on 60, worse on none. One IoU drop > 0.01 (00001147, 0.777 -> 0.769,
  program unchanged: CAD rebuild variance). 25 fall back to v3 (11 failed even at 96 GB, the rest
  have no CAD program).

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

00000607 (thin bent strip) is not fixed by either: no prism fits it.
