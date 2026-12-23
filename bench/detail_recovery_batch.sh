#!/bin/bash
# Detail recovery over many parts: array task i runs parts i*K+1 .. i*K+K of <parts.txt>
# one after another (a one-part-per-task array exceeds the ORCD per-user job limit).
#   sbatch --array=0-$(( (N+K-1)/K - 1 )) bench/detail_recovery_batch.sh <runs_dir> <stl_dir> <parts.txt> <out_runs_dir> [K=10]
#SBATCH -p mit_normal,mit_preemptable
#SBATCH -c 4
#SBATCH --mem=24G
#SBATCH -t 12:00:00
#SBATCH --requeue
set -u
RUNS=$1; STLS=$2; PARTS=$3; OUT=$4; K=${5:-10}
P=/orcd/pool/007/a_lin
module load apptainer/1.5.2 2>/dev/null || export PATH=/orcd/software/core/001/pkg/apptainer/1.5.2/bin:$PATH
for n in $(seq $((SLURM_ARRAY_TASK_ID * K + 1)) $((SLURM_ARRAY_TASK_ID * K + K))); do
  part=$(sed -n "${n}p" $PARTS); [ -z "$part" ] && break
  [ -f $OUT/$part/best_greedy_parallel_iterative.stl ] && continue   # resumable after requeue
  mkdir -p $OUT/$part
  echo "[$(date +%T)] $part"
  apptainer exec -B /orcd $P/envs/cadfit-sandbox bash -c "export OMP_NUM_THREADS=4; \
    timeout 5400 $P/envs/cadfit-venv/bin/python detail_recovery.py $STLS/$part.stl $RUNS/$part/best_greedy_parallel_iterative.py \
      $OUT/$part/best_greedy_parallel_iterative.py --json $OUT/$part/detail_recovery.json \
    && $P/envs/cadfit-venv/bin/python bench/cad_replay.py $OUT/$part/best_greedy_parallel_iterative.py $OUT/$part/best_greedy_parallel_iterative.stl" \
    || echo "[$(date +%T)] $part failed"
done
