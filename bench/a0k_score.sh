#!/bin/bash
#SBATCH -p mit_normal
#SBATCH -c 32
#SBATCH --mem=240G
#SBATCH -t 12:00:00
#SBATCH -o /orcd/scratch/orcd/010/a_lin/cadfit_a0k/bench/runs/arms_logs/a0k_score_%j.log
# Ghadi 2026-12-10: IoU + one-sided Hausdorff (hd_in) on the 300 abc0000 parts, v3 seed 0. Soup judge (raw ABC).
cd /orcd/scratch/orcd/010/a_lin/cadfit_a0k
module load apptainer/1.5.2 2>/dev/null || export PATH=/orcd/software/core/001/pkg/apptainer/1.5.2/bin:$PATH
apptainer exec -B /orcd /orcd/pool/007/a_lin/envs/cadfit-sandbox /orcd/pool/007/a_lin/envs/cadfit-venv/bin/python bench/score.py \
  --runs bench/runs/a0k_v3 --stl-dir bench/drive/abc0000 --judge soup --cad --jobs 16 --out bench/runs/a0k_scores.json
