#!/usr/bin/env python3
"""Finish parts whose run was stopped inside the last step, EXEC-VERIFY (time or memory limit).

The search is complete and its program is on disk; what is missing is the judging of the
variants. This runs exec_verify.verify again on the saved program and the saved fallback
programs (exec_verify/exec_<name>.py), then delivers as run_pipeline.py does: chosen program
and executed shape -> best_greedy_parallel_iterative.{py,stl}, record -> final_iou.json.
Use a code tree whose bench/score.py went through bench/gwn_parallel_patch.py and set
CADFIT_GWN_PROCS: the judge's values are the same, only computed in parallel.

  python <code tree>/bench/finish_exec_verify.py <run_dir> <stl_dir> <part>
"""
import json
import os
import shutil
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import exec_verify  # noqa: E402

if __name__ == '__main__':
    run, stls, part = sys.argv[1:4]
    d = os.path.abspath(os.path.join(run, part))
    gt = os.path.abspath(os.path.join(stls, part + '.stl'))
    prog, final = (os.path.join(d, 'best_greedy_parallel_iterative' + e) for e in ('.py', '.stl'))
    out = os.path.join(d, 'final_iou.json')
    if os.path.exists(out):
        sys.exit(f'{part}: already finished')
    old = os.path.join(d, 'exec_verify')
    if not os.path.exists(os.path.join(old, 'exec_original.py')):
        sys.exit(f'{part}: did not reach EXEC-VERIFY')
    t0 = time.time()
    # `original` and `fused` come from the program itself; identical programs are run once.
    alts = [('search', os.path.join(d, 'best_greedy_parallel.py'))]
    alts += [(n, os.path.join(old, f'exec_{n}.py')) for n in ('single', 'single2', 'single3', 'section')
             if os.path.exists(os.path.join(old, f'exec_{n}.py'))]
    rec = exec_verify.verify(prog, gt, os.path.join(d, 'exec_verify_resumed'), alts)
    for k, v in rec['variants'].items():
        print(f"   {k}: built={v.get('built')} valid={v.get('valid')} iou_exec={v.get('iou_exec', 0):.6f} {v.get('error') or ''}")
    if os.path.exists(out):
        sys.exit(f'{part}: finished by another process meanwhile')
    if rec.get('chosen'):
        shutil.copy2(rec['program'], prog)
        shutil.copy2(rec['stl'], final)
        iou = rec['variants'][rec['chosen']]['iou_exec']
    else:
        rec.update(chosen_valid=False, validity_gated_iou=0.0, delivered_unverified=True)
        iou = 0.0
    json.dump({'final_iou': iou, 'stl_id': part, 'ground_truth': gt, 'reconstruction': final,
               'duration': None, 'resumed_exec_verify_seconds': round(time.time() - t0, 1),
               'exec_verify': rec}, open(out + '.tmp', 'w'), indent=2)
    os.replace(out + '.tmp', out)
    print(f"{part}: delivered {rec.get('chosen')} iou_exec={iou:.6f} in {time.time() - t0:.0f}s")
