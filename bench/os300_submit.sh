#!/bin/bash
# Open-weight agents on all 300 fresh2 parts (review-stage/OPENSOURCE300_PROTOCOL.md).
# 6 models x {code, skills} x 1 episode, tools from the frozen v3 tree (tv_v3_src = 92ab47a),
# 5 chunks of 60 parts per model, one H200 each (6 h; rerun the same command to resume:
# finished episodes are skipped and jobs already queued for a chunk are not duplicated).
#
#   ssh orcd 'cd /orcd/pool/007/a_lin/cadfit && bash bench/os300_submit.sh [model ...]'
set -eu
SRC=$PWD/bench/runs/tv_v3_src
[ "$(cat $SRC/SOURCE.txt)" = "git archive 92ab47acea3672f6f93ccdfd9d0c6074c35b0e7e" ] || { echo "tv_v3_src is not 92ab47a"; exit 1; }
MODELS=${*:-gemma4-31b qwen36-35b-a3b qwen38-27b gptoss-120b gptoss-20b devstral2-24b}
NCHUNK=5
OUT=bench/runs/os300; mkdir -p $OUT bench/runs/agentsk_logs
ls bench/cadbench/fresh2/*.stl | xargs -n1 basename | sed 's/\.stl$//' | sort > $OUT/parts.txt
[ "$(wc -l < $OUT/parts.txt)" = 300 ] || { echo "expected 300 fresh2 parts"; exit 1; }
split -n l/$NCHUNK -d -a 1 $OUT/parts.txt $OUT/chunk_
QUEUED=$(squeue -u $USER -h -o %j)
for m in $MODELS; do
  for c in $(seq 0 $((NCHUNK - 1))); do
    name=os300_${m}_c$c
    echo "$QUEUED" | grep -qx "$name" && { echo "queued: $name"; continue; }
    sbatch -J $name -p mit_normal_gpu,mit_preemptable --requeue --gres=gpu:h200:1 -c 32 --mem=240G \
      -t 06:00:00 --constraint=rocky8 -o bench/runs/agentsk_logs/%x_%j.log \
      --export=ALL,CADFIT_SRC=$SRC,CADFIT_AGENT_EXEC=1 $SRC/bench/agentsk_job.sh $m \
      --toolsets code skills --stl-dir bench/cadbench/fresh2 --parts $(cat $OUT/chunk_$c) \
      --tag os300 --jobs 8
  done
done
squeue -u $USER -o "%.10i %.26j %.3t %.10M %R" | grep -E "os300|JOBID"
