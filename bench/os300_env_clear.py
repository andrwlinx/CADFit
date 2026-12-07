#!/usr/bin/env python3
"""Replay-failure recovery for the open-weight 300-part study (OPENSOURCE300_PROTOCOL.md, amendment
2026-11-27): the same rule as the held-out study (HELDOUT_PROTOCOL.md, 2026-11-05). Every episode whose
CAD replay failure is eligible (score.env_failure: 'setup' = the sandbox could not be set up, including
another job's mounts leaking into it; 'resource' = rc -9 kill or the 900 s timeout) has its cached replay
record and score removed, in every cell alike, so agentsk_score.py judges that program once more.
One pass per score file: the original is kept as <out>.pre_recovery.json, a second pass is refused, and
the recovery result (cached) is terminal.

  python3 bench/os300_env_clear.py bench/runs/os300 bench/runs/os300_scores_a.json [--dry-run]
"""
import argparse
import json
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import env_failure  # noqa: E402

SUFFIXES = ('_cad.json', '_cad.stl', '_score_robust_cad.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('run_dir', help='bench/runs/os300')
    ap.add_argument('scores', help='agentsk_score.py output of the first pass')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    keep = a.scores[:-5] + '.pre_recovery.json'
    log_path = os.path.join(a.run_dir, 'env_cleared.json')
    log = json.load(open(log_path)) if os.path.exists(log_path) else []
    if not a.dry_run and any(e['scores'] == os.path.basename(a.scores) for e in log):
        sys.exit(f'{a.scores} was already cleared once ({log_path}); recovery is a single pass')
    if not a.dry_run and not os.path.exists(keep):
        shutil.copy2(a.scores, keep)
    conds = json.load(open(keep if os.path.exists(keep) else a.scores))['conditions']
    entry = {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'scores': os.path.basename(a.scores),
             'dry_run': a.dry_run, 'cells': {}}
    for cell, parts in sorted(conds.items()):
        hit = {p: r.get('cad_error') for p, r in parts.items() if env_failure(r.get('cad_error'))}
        kinds = {}
        for p, e in hit.items():
            k = env_failure(e)
            kinds[k] = kinds.get(k, 0) + 1
            base = os.path.join(a.run_dir, cell, p, 'agent_model')
            for s in SUFFIXES:
                if os.path.exists(base + s) and not a.dry_run:
                    os.remove(base + s)
        print(f'{cell:24s} {len(hit):4d} cleared {kinds}')
        entry['cells'][cell] = {'cleared': {p: (hit[p] or '')[:300] for p in sorted(hit)}, 'kinds': kinds}
    if not a.dry_run:
        json.dump(log + [entry], open(log_path, 'w'), indent=1)


if __name__ == '__main__':
    main()
