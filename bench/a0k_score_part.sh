#!/bin/bash
#SBATCH -p mit_normal
#SBATCH -c 32
#SBATCH --mem=240G
#SBATCH -t 12:00:00
# Ghadi 2026-12-10: IoU + one-sided Hausdorff on abc0000, v3 seed 0, soup judge; one subset of parts.
#   sbatch bench/a0k_score_part.sh <stl_subset_dir> <out.json> [run_dir, default bench/runs/a0k_v3]
cd /orcd/scratch/orcd/010/a_lin/cadfit_a0k
module load apptainer/1.5.2 2>/dev/null || export PATH=/orcd/software/core/001/pkg/apptainer/1.5.2/bin:$PATH
apptainer exec -B /orcd /orcd/pool/007/a_lin/envs/cadfit-sandbox /orcd/pool/007/a_lin/envs/cadfit-venv/bin/python bench/score.py \
  --runs ${3:-bench/runs/a0k_v3} --stl-dir $1 --judge soup --cad --jobs 16 --out $2
