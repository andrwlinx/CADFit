#!/bin/bash
# Finish parts stopped inside EXEC-VERIFY (bench/finish_exec_verify.py), one part per array task.
#   sbatch --array=0-N bench/finish_exec_verify_job.sh <run_dir> <stl_dir> <parts.txt> <patched code tree>
# (code tree patched with bench/gwn_parallel_patch.py; 00000390 was run with --mem=240G)
#SBATCH -p mit_normal,mit_preemptable
#SBATCH -c 48
#SBATCH --mem=120G
#SBATCH -t 06:00:00
#SBATCH --requeue
part=$(sed -n "$((SLURM_ARRAY_TASK_ID + 1))p" $3); P=/orcd/pool/007/a_lin
module load apptainer/1.5.2 2>/dev/null || export PATH=/orcd/software/core/001/pkg/apptainer/1.5.2/bin:$PATH
export CADFIT_GWN_PROCS=8 CADFIT_GWN_MIN_TRI=100000 OMP_NUM_THREADS=1 PYTHONUNBUFFERED=1
apptainer exec -B /orcd $P/envs/cadfit-sandbox $P/envs/cadfit-venv/bin/python $4/bench/finish_exec_verify.py $1 $2 $part
