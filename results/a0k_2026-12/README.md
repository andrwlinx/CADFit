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
