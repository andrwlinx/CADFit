#!/bin/bash
# Detail recovery (detail_recovery.py) on one part per array task, in the CADFit container.
#   sbatch --array=0-N bench/detail_recovery_job.sh <runs_dir> <stl_dir> <parts.txt> <out_runs_dir>
# Writes <out_runs_dir>/<part>/best_greedy_parallel_iterative.py (+ .stl mesh of that program and
# detail_recovery.json), so bench/score.py --runs <out_runs_dir> --cad judges it like any run.
#SBATCH -p mit_normal,mit_preemptable
#SBATCH -c 4
#SBATCH --mem=24G
#SBATCH -t 04:00:00
#SBATCH --requeue
set -eu
RUNS=$1; STLS=$2; PARTS=$3; OUT=$4
P=/orcd/pool/007/a_lin
part=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" $PARTS)
mkdir -p $OUT/$part
module load apptainer/1.5.2 2>/dev/null || export PATH=/orcd/software/core/001/pkg/apptainer/1.5.2/bin:$PATH
apptainer exec -B /orcd $P/envs/cadfit-sandbox bash -c "export OMP_NUM_THREADS=4; \
  $P/envs/cadfit-venv/bin/python detail_recovery.py $STLS/$part.stl $RUNS/$part/best_greedy_parallel_iterative.py \
    $OUT/$part/best_greedy_parallel_iterative.py --json $OUT/$part/detail_recovery.json \
  && $P/envs/cadfit-venv/bin/python bench/cad_replay.py $OUT/$part/best_greedy_parallel_iterative.py $OUT/$part/best_greedy_parallel_iterative.stl"
