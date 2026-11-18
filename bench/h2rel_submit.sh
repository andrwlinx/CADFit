#!/bin/bash
# Released-CADFit arms on fresh2 (amendment 2026-11-17, review-stage/HELDOUT_PROTOCOL.md).
#
#   ssh orcd 'cd /orcd/pool/007/a_lin/cadfit && COMMIT=<sha> bash bench/h2rel_submit.sh'
#
# Freezes rel from upstream fb31f63 + d0's two infrastructure patches (bench/rel_infra.patch = the
# run_pipeline.py hunks of d0_infra.patch rebased onto fb31f63, whose tree has no cq_worker.py), freezes the runner tree h2rel_src from
# COMMIT (it holds bench/released_deliver.py and the rel arm of run_parallel_arms.sh), and submits
# 12 chunks x 25 parts, JOBS=3, SEED 0. Each part's relx delivery runs right after its rel search,
# importing exec_verify from arm dx's frozen tree (bench/runs/h2s0_dx_code, which must exist).
set -eu
COMMIT=${COMMIT:?set COMMIT to the commit that adds this amendment}
STLS=${STLS:-bench/cadbench/fresh2}
REL=${REL:-fb31f63}
NCHUNK=12
EXCL="node[1700-1705,1708-1709,1800-1805]"
git diff --quiet HEAD -- . ':!bench/runs' || { echo "uncommitted changes"; exit 1; }
[ "$(git rev-parse HEAD)" = "$(git rev-parse "$COMMIT")" ] || { echo "checkout is not at COMMIT"; exit 1; }
[ -f bench/runs/h2s0_dx_code/exec_verify.py ] || { echo "arm dx frozen tree missing"; exit 1; }
git cat-file -e "$REL^{commit}" || git fetch origin
freeze() {  # <commit> <dir>
  [ -f "$2/run_pipeline.py" ] && { echo "frozen: $2 ($(head -1 "$2/SOURCE.txt"))"; return; }
  mkdir -p "$2"
  git archive "$1" | tar -x -C "$2"
  rm -rf "$2/bench/runs" "$2/bench/cadbench"
  mkdir -p "$2/bench"
  ln -s "$PWD/bench/runs" "$2/bench/runs"
  ln -s "$PWD/bench/cadbench" "$2/bench/cadbench"
  echo "git archive $(git rev-parse "$1")" > "$2/SOURCE.txt"
  echo "froze $1 -> $2"
}
freeze "$REL" bench/runs/h2s0_rel_code
grep -q patches bench/runs/h2s0_rel_code/SOURCE.txt || {
  git apply --directory=bench/runs/h2s0_rel_code bench/rel_infra.patch
  git apply --directory=bench/runs/h2s0_rel_code bench/d0_seed.patch
  echo "+ patches: bench/rel_infra.patch (= d0_infra.patch run_pipeline.py hunks, rebased onto fb31f63) bench/d0_seed.patch" >> bench/runs/h2s0_rel_code/SOURCE.txt
}
freeze "$COMMIT" bench/runs/h2rel_src
echo "cohort $STLS: $(ls $STLS/*.stl | wc -l) parts"
mkdir -p bench/runs/arms_logs
A="-p mit_normal,mit_preemptable --requeue --exclude=$EXCL --constraint=rocky8 -t 12:00:00 --array=0-$((NCHUNK - 1))"
export RUNNER_SRC=bench/runs/h2rel_src
SEED=0 JOBS=3 sbatch -J h2rel $A bench/arms_job.sh $STLS h2s0 $NCHUNK "rel"
squeue -u $USER
